const express = require('express');
const router = express.Router();
const { recommendInterpreters } = require('../services/recommendationService');
const path = require('path');
const { spawn } = require('child_process');
const { randomUUID } = require('crypto');

const PYTHON_EXEC = process.env.PYTHON_PATH || 'python3';
const REPORT_GENERATOR_PATH = path.join(__dirname, '..', '..', 'python', 'report_generator.py');
const JOB_TTL_MS = Number(process.env.RECOMMENDATION_JOB_TTL_MS || 1000 * 60 * 60); // default 1hr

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

      if (!stdout.trim()) {
        const error = new Error('Report generator produced empty output');
        error.detail = stderr;
        return reject(error);
      }

      resolve(stdout);
    });

    const payload = { project, interpreters };
    subprocess.stdin.write(JSON.stringify(payload));
    subprocess.stdin.end();
  });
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
        const reportHtml = await generateReport({
          eventType,
          industries,
          languages,
          priorities,
          additionalRequests,
          requiredPeople
        }, interpretersForReport);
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
          recommendationInput,
          interpreters: interpretersForReport,
          durations: {
            totalMs: overallDurationMs,
            reportMs: reportDurationMs
          }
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

  recommendationJobs.delete(jobId);
  return res.status(200).json({
    success: true,
    status: 'completed',
    html: job.html,
    recommendationInput: job.recommendationInput,
    interpreters: job.interpreters,
    durations: job.durations
  });
});

module.exports = router;
