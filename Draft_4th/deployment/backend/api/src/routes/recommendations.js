const express = require('express');
const router = express.Router();
const { recommendInterpreters } = require('../services/recommendationService');
const { generatePdfFromHtml } = require('../utils/pdfGenerator');
const path = require('path');
const { spawn } = require('child_process');
const { randomUUID } = require('crypto');
const os = require('os');
const fsPromises = require('fs/promises');

const PYTHON_EXEC = process.env.PYTHON_PATH || 'python3';
const REPORT_GENERATOR_PATH = path.join(__dirname, '..', '..', 'python', 'report_generator.py');
const JOB_TTL_MS = Number(process.env.RECOMMENDATION_JOB_TTL_MS || 1000 * 60 * 60); // default 1hr
const DOCX_TEMPLATE_PATH = path.join(__dirname, '..', '..', 'templates', 'recommendation_template.docx');
const DOCX_GENERATOR_PATH = path.join(__dirname, '..', '..', 'python', 'docx_report_generator.py');

const METRIC_DETAILS = [
  {
    key: 'expertise',
    label: '전문성',
    description: '전문 분야 지식과 전문 용어 이해도를 평가합니다.'
  },
  {
    key: 'accuracy',
    label: '정확성',
    description: '의미 전달 충실도와 발화 명료성을 측정합니다.'
  },
  {
    key: 'experience',
    label: '경력',
    description: '프로젝트 수행 경험의 양과 최신성을 반영합니다.'
  },
  {
    key: 'reliability',
    label: '신뢰성',
    description: '협업 태도, 준비성, 일정 준수 능력을 평가합니다.'
  },
  {
    key: 'targetFit',
    label: '타깃 업계 적합성',
    description: '요구 산업과의 적합도를 종합적으로 분석합니다.'
  }
];

const ATTRIBUTE_PLACEHOLDERS = [
  { placeholder: 'expertise', prop: 'expertise' },
  { placeholder: 'accuracy', prop: 'accuracy' },
  { placeholder: 'experience', prop: 'experience' },
  { placeholder: 'reliability', prop: 'reliability' },
  { placeholder: 'target_fit', prop: 'targetFit' },
  { placeholder: 'overall', prop: 'overall' }
];

const recommendationJobs = new Map();

function sweepExpiredJobs() {
  const now = Date.now();
  for (const [jobId, job] of recommendationJobs.entries()) {
    if (job.createdAt && now - job.createdAt > JOB_TTL_MS) {
      recommendationJobs.delete(jobId);
    }
  }
}

function generateReport(project, interpreters) {
  return new Promise((resolve, reject) => {
    const subprocess = spawn(PYTHON_EXEC, [REPORT_GENERATOR_PATH], {
      stdio: ['pipe', 'pipe', 'pipe']
    });

    let stdout = '';
    let stderr = '';

    subprocess.stdout.on('data', (chunk) => {
      stdout += chunk.toString();
    });

    subprocess.stderr.on('data', (chunk) => {
      stderr += chunk.toString();
    });

    subprocess.on('error', (error) => {
      reject(error);
    });

    subprocess.on('close', (code) => {
      if (code !== 0) {
        const error = new Error(stderr || `Report generator exited with code ${code}`);
        error.code = code;
        return reject(error);
      }

      const trimmed = stdout.trim();
      if (!trimmed) {
        const error = new Error('Report generator produced empty output');
        error.detail = stderr;
        return reject(error);
      }

      try {
        const parsed = JSON.parse(trimmed);
        resolve({
          html: parsed.html || '',
          placeholders: parsed.placeholders || null
        });
      } catch (_jsonError) {
        resolve({
          html: trimmed,
          placeholders: null
        });
      }
    });

    const payload = { project, interpreters };
    subprocess.stdin.write(JSON.stringify(payload));
    subprocess.stdin.end();
  });
}

const formatScore = (value) => {
  if (value === undefined || value === null || Number.isNaN(Number(value))) {
    return '-';
  }
  return Number(value).toFixed(1);
};

const formatList = (items, placeholder = '정보 없음') => {
  if (!Array.isArray(items) || items.length === 0) {
    return placeholder;
  }
  const normalized = items
    .map((item) => {
      if (item === null || item === undefined) {
        return null;
      }
      if (typeof item === 'string' || typeof item === 'number') {
        return String(item);
      }
      if (typeof item === 'object') {
        return item.industry || item.language || item.type || item.name || item.label || null;
      }
      return null;
    })
    .filter((value) => typeof value === 'string' && value.trim().length > 0);

  if (normalized.length === 0) {
    return placeholder;
  }

  const uniqueValues = [...new Set(normalized.map((value) => value.trim()))];
  return uniqueValues.join(', ');
};

const buildOverviewText = (project = {}, primary, secondary) => {
  const industries = formatList(project.industries, '산업 정보 없음');
  const languages = formatList(project.languages, '언어 정보 없음');
  const priorities = formatList(project.priorities, '우선순위 정보 없음');
  const requiredPeople = project.requiredPeople ? `${project.requiredPeople}명` : '미정';
  const lines = [
    `프로젝트 산업 분야: ${industries}`,
    `통역 언어: ${languages}`,
    `필요 인원: ${requiredPeople}`,
    `우선순위 항목: ${priorities}`
  ];
  if (primary) {
    lines.push(`1순위 추천: ${primary.name} (점수 ${formatScore(primary.score)})`);
  }
  if (secondary) {
    lines.push(`2순위 추천: ${secondary.name} (점수 ${formatScore(secondary.score)})`);
  }
  return lines.join('\n');
};

const buildComparisonSummary = (project = {}, primary, secondary) => {
  const parts = [];
  if (primary) {
    parts.push(`1순위 ${primary.name} 통역사는 ${formatList(primary.matchedIndustries, '산업 정보 없음')} 분야 경험과 ${formatList(primary.matchedLanguages, '언어 정보 없음')} 통역 이력을 보유하고 있습니다.`);
  }
  if (secondary) {
    parts.push(`2순위 ${secondary.name} 통역사는 ${formatList(secondary.matchedIndustries, '산업 정보 없음')} 분야에서 강점을 보이며 ${formatList(secondary.matchedLanguages, '언어 정보 없음')} 통역 경험이 있습니다.`);
  }
  if (project.additionalRequests) {
    parts.push(`추가 요청 사항: ${project.additionalRequests}`);
  }
  return parts.join('\n');
};

const buildMetricExplanation = () => METRIC_DETAILS
  .map(({ label, description }) => `${label}: ${description}`)
  .join('\n');

const buildEvaluationText = (candidate, rankLabel = '') => {
  if (!candidate) {
    return `${rankLabel} 후보가 선택되지 않았습니다.`;
  }
  const reasonText = Array.isArray(candidate.reasons) && candidate.reasons.length > 0
    ? `주요 근거: ${candidate.reasons.slice(0, 5).join('; ')}.`
    : '';
  const industries = formatList(candidate.matchedIndustries, '산업 정보 없음');
  const languages = formatList(candidate.matchedLanguages, '언어 정보 없음');
  const interpretationTypes = formatList(candidate.matchedInterpretationTypes, '유형 정보 없음');
  const scoreLine = `가중치 기반 점수: ${formatScore(candidate.score)}점 (유사도 ${formatScore(candidate.similarityScore)} 포함).`;
  return [
    `${candidate.name} 통역사는 ${industries} 분야 경험과 ${languages} 통역 역량을 보유하고 있습니다.`,
    `주요 통역 유형: ${interpretationTypes}.`,
    reasonText,
    scoreLine
  ].filter(Boolean).join('\n');
};

const buildPlaceholderMapping = (jobId, job) => {
  if (job.docxPlaceholders && typeof job.docxPlaceholders === 'object') {
    return Object.fromEntries(
      Object.entries(job.docxPlaceholders).map(([key, value]) => [
        key,
        value === undefined || value === null ? '' : String(value)
      ])
    );
  }

  const project = job.recommendationInput || {};
  const primary = job.interpreters?.[0] || null;
  const secondary = job.interpreters?.[1] || null;

  const projectTitle = project.eventType || 'CommuniLab 추천 프로젝트';
  const projectDate = project.eventDate || new Date().toISOString().split('T')[0];

  const placeholders = {
    '{{project_title}}': projectTitle,
    '{{project_date}}': projectDate,
    '{{overview_text}}': buildOverviewText(project, primary, secondary),
    '{{comparison_summary}}': buildComparisonSummary(project, primary, secondary),
    '{{metric_explanation}}': buildMetricExplanation(),
    '{{primary.name}}': primary?.name || '선정되지 않음',
    '{{secondary.name}}': secondary?.name || '선정되지 않음',
    '{{primary.evaluation_text}}': buildEvaluationText(primary, '1순위'),
    '{{secondary.evaluation_text}}': buildEvaluationText(secondary, '2순위')
  };

  ATTRIBUTE_PLACEHOLDERS.forEach(({ placeholder, prop }) => {
    placeholders[`{{primary.attribute_scores.${placeholder}}}`] = formatScore(primary?.attributeScores?.[prop]);
    placeholders[`{{secondary.attribute_scores.${placeholder}}}`] = secondary
      ? formatScore(secondary.attributeScores?.[prop])
      : '-';
  });

  return placeholders;
};

async function generateDocxDocument(jobId, job) {
  if (!DOCX_TEMPLATE_PATH) {
    throw new Error('DOCX 템플릿 경로가 설정되지 않았습니다.');
  }

  const placeholders = buildPlaceholderMapping(jobId, job);
  const tempDir = await fsPromises.mkdtemp(path.join(os.tmpdir(), 'communilab-docx-'));
  const outputPath = path.join(tempDir, `communilab-report-${jobId}.docx`);

  await new Promise((resolve, reject) => {
    const subprocess = spawn(PYTHON_EXEC, [DOCX_GENERATOR_PATH, DOCX_TEMPLATE_PATH, outputPath], {
      stdio: ['pipe', 'pipe', 'pipe']
    });

    let stderr = '';

    subprocess.stderr.on('data', (chunk) => {
      stderr += chunk.toString();
    });

    subprocess.on('error', (error) => {
      reject(error);
    });

    subprocess.on('close', (code) => {
      if (code !== 0) {
        return reject(new Error(stderr || `DOCX generator exited with code ${code}`));
      }
      resolve();
    });

    subprocess.stdin.write(JSON.stringify({ placeholders }));
    subprocess.stdin.end();
  });

  const buffer = await fsPromises.readFile(outputPath);
  await fsPromises
    .rm(outputPath, { force: true })
    .catch(() => {});
  await fsPromises
    .rm(tempDir, { recursive: true, force: true })
    .catch(() => {});
  return buffer;
}

router.post('/', async (req, res) => {
  sweepExpiredJobs();

  const overallStart = process.hrtime.bigint();
  try {
    const {
      clientId,
      eventType,
      eventDate,
      requiredPeople,
      interpretationTypes = [],
      languages = [], // Assuming this is an array, but Python script expects a single string
      industries = [],
      experienceLevel,
      dailyWorkHours,
      standbyTime,
      priorities = [],
      additionalRequests = ''} = req.body || {};

    if (!clientId) {
      return res.status(400).json({
        success: false,
        message: 'clientId는 필수입니다.'});
    }
    if (!languages || languages.length === 0) {
        return res.status(400).json({
            success: false,
            message: '언어는 필수입니다.'});
    }
    if (!industries || industries.length === 0) {
        return res.status(400).json({
            success: false,
            message: '산업 분야는 필수입니다.'});
    }
    if (!requiredPeople) {
        return res.status(400).json({
            success: false,
            message: '필요 인원 수는 필수입니다.'});
    }
    if (!additionalRequests) {
        return res.status(400).json({
            success: false,
            message: '프로젝트 상세 설명은 필수입니다.'});
    }

    const recommendationInput = {
      eventType,
      eventDate,
      requiredPeople,
      interpretationTypes,
      languages,
      industries,
      experienceLevel,
      dailyWorkHours,
      standbyTime,
      priorities,
      additionalRequests
    };

    const jobId = randomUUID();
    recommendationJobs.set(jobId, {
      status: 'pending',
      createdAt: Date.now(),
      clientId,
      logStartTime: overallStart
    });

    res.status(202).json({
      success: true,
      jobId
    });

    (async () => {
      try {
        const result = await recommendInterpreters(recommendationInput);

        const sortedRecommendations = [...(result.recommendations || [])]
          .sort((a, b) => (b.score ?? 0) - (a.score ?? 0));

        const interpretersForReport = sortedRecommendations.map((item, index) => ({
          rank: index + 1,
          name: item.name,
          talentId: item.talentId,
          scores: {
            score: item.score,
            industryScore: item.industryScore,
            similarityScore: item.similarityScore,
            experienceScore: item.experienceScore,
            ratingScore: item.ratingScore
          },
          attributeScores: item.attributeScores || {},
          priorityBreakdown: item.priorityBreakdown || {},
          matchedIndustries: item.matchedIndustries || [],
          matchedLanguages: item.matchedLanguages || [],
          matchedInterpretationTypes: item.matchedInterpretationTypes || [],
          reasons: item.reasons || [],
          clientFeedbackText: item.profile?.clientFeedbackText,
          comlabFeedbackText: item.profile?.comlabFeedbackText,
          profile: item.profile || {},
          profileSummary: item.interpreter?.summaries || {},
          interpreter: item.interpreter || {}
        }));

        if (interpretersForReport.length === 0) {
        recommendationJobs.set(jobId, {
          status: 'failed',
          createdAt: Date.now(),
          error: '추천 결과가 없습니다.'});
          return;
        }

        const reportStart = process.hrtime.bigint();
        const reportResult = await generateReport({
          eventType,
          industries,
          languages,
          priorities,
          additionalRequests,
          requiredPeople
        }, interpretersForReport);
        const reportHtml = reportResult.html;
        const docxPlaceholders = reportResult.placeholders;
        const reportEnd = process.hrtime.bigint();
        const reportDurationMs = Number(reportEnd - reportStart) / 1_000_000;

        const overallDurationMs = Number(process.hrtime.bigint() - overallStart) / 1_000_000;
        console.log(
          `추천 응답 완료: ${clientId} / 총 소요 ${overallDurationMs.toFixed(0)}ms (보고서 ${reportDurationMs.toFixed(0)}ms 포함)`
        );

        recommendationJobs.set(jobId, {
          status: 'completed',
          createdAt: Date.now(),
          html: reportHtml,
          docxPlaceholders,
          recommendationInput,
          interpreters: interpretersForReport,
          durations: {
            totalMs: overallDurationMs,
            reportMs: reportDurationMs
          },
          htmlRetrieved: false,
          htmlRetrieved: false,
          docxRetrieved: false,
          pdfRetrieved: false
        });
      } catch (jobError) {
        console.error('추천 보고서 생성 파이프라인 오류:', jobError);
        recommendationJobs.set(jobId, {
          status: 'failed',
          createdAt: Date.now(),
          error: jobError.message || '보고서 생성 실패'});
      }
    })();

  } catch (error) {
    console.error('추천 생성 오류:', error);
    const failureDurationMs = Number(process.hrtime.bigint() - overallStart) / 1_000_000;
    console.error(`추천 생성 실패: ${failureDurationMs.toFixed(0)}ms 경과 (clientId: ${req.body?.clientId || 'unknown'})`);
    res.status(500).type('application/json').send({
      success: false,
      message: '추천 보고서 생성 중 오류가 발생했습니다.',
      error: error.message
    });
  }
});

router.get('/:jobId', (req, res) => {
  sweepExpiredJobs();

  const { jobId } = req.params;
  const job = recommendationJobs.get(jobId);

  if (!job) {
    return res.status(404).json({
      success: false,
      status: 'not_found',
      message: '유효하지 않은 작업 ID 입니다.'});
  }

  if (job.status === 'pending') {
    return res.status(202).json({
      success: true,
      status: 'pending'});
  }

  if (job.status === 'failed') {
    recommendationJobs.delete(jobId);
    return res.status(500).json({
      success: false,
      status: 'failed',
      message: job.error || '추천 보고서 생성에 실패했습니다.'});
  }

  job.htmlRetrieved = true;
  if (job.docxRetrieved && job.pdfRetrieved) {
    recommendationJobs.delete(jobId);
  } else {
    recommendationJobs.set(jobId, job);
  }
  return res.status(200).json({
    success: true,
    status: 'completed',
    html: job.html,
    recommendationInput: job.recommendationInput,
    interpreters: job.interpreters,
    durations: job.durations
  });
});

router.get('/:jobId/docx', async (req, res) => {
  sweepExpiredJobs();

  const { jobId } = req.params;
  const job = recommendationJobs.get(jobId);

  if (!job) {
    return res.status(404).json({
      success: false,
      status: 'not_found',
      message: '유효하지 않은 작업 ID 입니다.'});
  }

  if (job.status === 'pending') {
    return res.status(202).json({
      success: true,
      status: 'pending'});
  }

  if (job.status === 'failed') {
    recommendationJobs.delete(jobId);
    return res.status(500).json({
      success: false,
      status: 'failed',
      message: job.error || '추천 보고서 생성에 실패했습니다.'});
  }

  try {
    const buffer = await generateDocxDocument(jobId, job);
    job.docxRetrieved = true;
    if (job.htmlRetrieved && job.pdfRetrieved) {
      recommendationJobs.delete(jobId);
    } else {
      recommendationJobs.set(jobId, job);
    }

    res.setHeader('Content-Type', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document');
    res.setHeader('Content-Disposition', `attachment; filename="communilab-report-${jobId}.docx"`);
    return res.status(200).send(buffer);
  } catch (error) {
    console.error('DOCX 보고서 생성 실패:', error);
    return res.status(500).json({
      success: false,
      status: 'failed',
      message: 'DOCX 보고서를 생성하지 못했습니다.'
    });
  }
});

router.get('/:jobId/pdf', async (req, res) => {
  sweepExpiredJobs();

  const { jobId } = req.params;
  const job = recommendationJobs.get(jobId);

  if (!job) {
    return res.status(404).json({
      success: false,
      status: 'not_found',
      message: '유효하지 않은 작업 ID 입니다.'});
  }

  if (job.status === 'pending') {
    return res.status(202).json({
      success: true,
      status: 'pending'});
  }

  if (job.status === 'failed') {
    recommendationJobs.delete(jobId);
    return res.status(500).json({
      success: false,
      status: 'failed',
      message: job.error || '추천 보고서 생성에 실패했습니다.'});
  }

  if (!job.html) {
    return res.status(500).json({
      success: false,
      status: 'missing_html',
      message: 'PDF 생성에 필요한 HTML이 존재하지 않습니다.'});
  }

  try {
    const pdfBuffer = await generatePdfFromHtml(job.html);
    job.pdfRetrieved = true;
    if (job.htmlRetrieved && job.docxRetrieved) {
      recommendationJobs.delete(jobId);
    } else {
      recommendationJobs.set(jobId, job);
    }

    res.setHeader('Content-Type', 'application/pdf');
    res.setHeader('Content-Disposition', `attachment; filename="communilab-report-${jobId}.pdf"`);
    return res.status(200).send(pdfBuffer);
  } catch (error) {
    console.error('PDF 보고서 생성 실패:', error);
    return res.status(500).json({
      success: false,
      status: 'pdf_generation_failed',
      message: 'PDF 보고서를 생성하지 못했습니다.'
    });
  }
});

module.exports = router;
