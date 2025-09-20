const express = require('express');
const router = express.Router();
const { recommendInterpreters } = require('../services/recommendationService');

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

    // For the Python script, languages should be a single string like "한국어-영어"
    // Assuming the frontend sends an array of language pairs, we'll take the first one for now.
    // A more robust solution would handle multiple language pairs or a specific format.
    const projectLanguage = languages[0]; 

    const recommendationInput = {
      eventType,
      eventDate,
      requiredPeople,
      interpretationTypes,
      languages: projectLanguage, // Pass the single language string
      industries,
      experienceLevel,
      dailyWorkHours,
      standbyTime,
      priorities,
      additionalRequests
    };

    const result = await recommendInterpreters(recommendationInput);

    // The Python script returns the HTML report directly in result.reportHtml
    res.send(result.reportHtml); // Send the HTML directly
    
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
