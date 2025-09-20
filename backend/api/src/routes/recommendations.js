const express = require('express');
const router = express.Router();
const { recommendInterpreters } = require('../services/recommendationService');

router.post('/', (req, res) => {
  try {
    const {
      clientId,
      eventType,
      eventDate,
      requiredPeople,
      interpretationTypes = [],
      languages = [],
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

    const result = recommendInterpreters(recommendationInput);

    res.json({
      success: true,
      message: '추천 결과가 생성되었습니다.',
      data: {
        clientId,
        eventDate,
        requiredPeople,
        recommendationInput,
        ...result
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
