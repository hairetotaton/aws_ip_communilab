const express = require('express');
const router = express.Router();
const { recommendInterpreters } = require('../services/recommendationService');
const path = require('path');
const { spawn } = require('child_process');

const PYTHON_EXEC = process.env.PYTHON_PATH || 'python3';
const REPORT_GENERATOR_PATH = path.join(__dirname, '..', '..', 'python', 'report_generator.py');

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
      additionalRequests = ''
    } = req.body || {};

    if (!clientId) {
      return res.status(400).json({
        success: false,
        message: 'clientId는 필수입니다.'
      });
    }
    if (!languages || languages.length === 0) {
        return res.status(400).json({
            success: false,
            message: '언어는 필수입니다.'
        });
    }
    if (!industries || industries.length === 0) {
        return res.status(400).json({
            success: false,
            message: '산업 분야는 필수입니다.'
        });
    }
    if (!requiredPeople) {
        return res.status(400).json({
            success: false,
            message: '필요 인원 수는 필수입니다.'
        });
    }
    if (!additionalRequests) {
        return res.status(400).json({
            success: false,
            message: '프로젝트 상세 설명은 필수입니다.'
        });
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

    const result = await recommendInterpreters(recommendationInput);

    let reportHtml = '';
    try {
      const interpretersForReport = (result.recommendations || []).map((item, index) => ({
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
        priorityBreakdown: item.priorityBreakdown || {},
        matchedIndustries: item.matchedIndustries || [],
        matchedLanguages: item.matchedLanguages || [],
        matchedInterpretationTypes: item.matchedInterpretationTypes || [],
        reasons: item.reasons || [],
        clientFeedbackText: item.profile?.clientFeedbackText,
        comlabFeedbackText: item.profile?.comlabFeedbackText
      }));

      if (interpretersForReport.length > 0) {
        reportHtml = await generateReport({
          eventType,
          industries,
          languages,
          priorities,
          additionalRequests,
          requiredPeople
        }, interpretersForReport);
      }
    } catch (reportError) {
      console.error('추천 보고서 생성 파이프라인 오류:', reportError);
      throw reportError;
    }

    if (reportHtml) {
      return res.status(200).type('text/html').send(reportHtml);
    }

    const emptyReportHtml = `<!DOCTYPE html>
<html lang="ko">
<head><meta charset="UTF-8"><title>추천 결과 없음</title></head>
<body>
  <h1>추천 결과가 없습니다</h1>
  <p>요청하신 조건에 맞는 통역사를 찾지 못했습니다.</p>
</body>
</html>`;

    return res.status(200).type('text/html').send(emptyReportHtml);
    
  } catch (error) {
    console.error('추천 생성 오류:', error);
    res.status(500).type('application/json').send({
      success: false,
      message: '추천 보고서 생성 중 오류가 발생했습니다.',
      error: error.message
    });
  }
});

module.exports = router;
