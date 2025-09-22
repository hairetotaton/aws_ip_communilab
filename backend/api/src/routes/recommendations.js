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

      try {
        const parsed = JSON.parse(stdout || '{}');
        resolve(parsed);
      } catch (parseError) {
        const error = new Error('Failed to parse report generator output');
        error.detail = stdout;
        return reject(error);
      }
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

    let reportBundle = null;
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
        reportBundle = await generateReport({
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
    }

    res.json({
      success: true,
      data: {
        clientId,
        recommendationInput,
        ...result,
        report: reportBundle
      }
    });
    
  } catch (error) {
    console.error('추천 생성 오류:', error);
    res.status(500).json({
      success: false,
      message: '추천 보고서 생성 중 오류가 발생했습니다.',
      error: error.message
    });
  }
});

module.exports = router;
