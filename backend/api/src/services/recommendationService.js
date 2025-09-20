const fs = require('fs');
const path = require('path');

const INTERPRETER_DATA_PATH = path.join(__dirname, '..', '..', 'data', 'interpreters.json');

const INDUSTRY_KEY_MAP = {
  'IT/기술/통신': 'pjt_it',
  '노동/노무/인사/HR': 'pjt_hr',
  '법률/규제/행정': 'pjt_law',
  '조선/해양/물류': 'pjt_ship',
  '금융/경제/보험/회계/세무': 'pjt_finance',
  'IPO/IR/투자자관계/증권상장': 'pjt_ipo',
  '에너지/자원/환경/기후': 'pjt_energy',
  '반도체/디스플레이/전자': 'pjt_semicon',
  '블록체인/가상화자산/핀테크': 'pjt_blockchain',
  '블록체인/가상자산/핀테크': 'pjt_blockchain',
  '의료/제약/보건/바이오': 'pjt_medical',
  '식품/농업/F&B': 'pjt_food',
  '소비재/유통/리테일/마케팅': 'pjt_consumer',
  '건설/건축/인프라': 'pjt_construction',
  '국방/안보/방위산업/무기': 'pjt_defense',
  '자동차/모빌리티/항공우주': 'pjt_auto',
  '외교/정치/국제관계/북한': 'pjt_politics',
  '배터리/전기화학/소재': 'pjt_battery',
  '문화/엔터/미디어/스포츠': 'pjt_culture'
};

const PRIORITY_KEY_MAP = {
  '전문성(Expertise) : 주제 지식 및 전문 용어 이해도': 'expertise',
  '정확성(Accuracy) : 의미 전달 충실도, 발화 명료성': 'accuracy',
  '경력(Experience) : 주요 프로젝트 수행 경험': 'experience',
  '신뢰성(Reliability) : 협업 태도, 일정 준수 능력': 'reliability',
  '타깃업계평가(Target Industry Fit) : 동종업계 이전 클라이언트의 피드백': 'targetFit'
};

const PRIORITY_WEIGHTS = [0.35, 0.25, 0.18, 0.12, 0.1];

const LANGUAGE_KEYWORDS = {
  '영어': ['영어', '한-영', '영-한', 'EN', 'English', '영문'],
  '중국어': ['중국어', '한-중', '중-한', '중문', 'Mandarin'],
  '대만어': ['대만어', '번체중국어', 'Taiwanese'],
  '일본어': ['일본어', '한-일', '일-한', 'JP', 'Japanese'],
  '스페인어': ['스페인어', '한-스', '스-한', 'Spanish'],
  '러시아어': ['러시아어', '한-러', '러-한', 'Russian'],
  '베트남어': ['베트남어', '한-베', '베-한', 'Vietnamese'],
  '아랍어': ['아랍어', 'Arabic'],
  '독일어': ['독일어', 'German'],
  '프랑스어': ['프랑스어', 'French']
};

const INTERPRETATION_KEYWORDS = {
  '순차통역': ['순차통역', '순차 통역', 'consecutive'],
  '동시통역': ['동시통역', '동시 통역', 'simultaneous'],
  '위스퍼링': ['위스퍼링', 'whispering']
};

function loadInterpreterData() {
  const raw = fs.readFileSync(INTERPRETER_DATA_PATH, 'utf-8');
  return JSON.parse(raw);
}

function tokenize(text) {
  if (!text) return [];
  return text
    .toLowerCase()
    .replace(/[^a-z0-9가-힣\s]/g, ' ')
    .split(/\s+/)
    .map((token) => token.trim())
    .filter((token) => token.length >= 2);
}

function buildFrequency(tokens) {
  return tokens.reduce((acc, token) => {
    acc[token] = (acc[token] || 0) + 1;
    return acc;
  }, {});
}

function cosineSimilarity(freqA, freqB) {
  const dotProduct = Object.keys(freqA).reduce((sum, token) => sum + (freqA[token] || 0) * (freqB[token] || 0), 0);
  const magnitudeA = Math.sqrt(Object.values(freqA).reduce((sum, value) => sum + value * value, 0));
  const magnitudeB = Math.sqrt(Object.values(freqB).reduce((sum, value) => sum + value * value, 0));
  if (magnitudeA === 0 || magnitudeB === 0) return 0;
  return dotProduct / (magnitudeA * magnitudeB);
}

function ratingToScore(rating) {
  if (!rating) return 0.5;
  if (typeof rating !== 'string') return 0.5;
  if (rating.includes('상')) return 1;
  if (rating.includes('중')) return 0.6;
  if (rating.includes('하')) return 0.3;
  return 0.5;
}

function createInterpreterProfiles(rawData) {
  const maxIndustryValueByKey = {};
  let maxExperienceLength = 0;

  const profiles = rawData.map((interpreter) => {
    const { profileText = '', specializationTags = [] } = interpreter;
    const combinedText = `${profileText}\n${specializationTags.join(' ')}`;
    const tokens = tokenize(combinedText);
    const freq = buildFrequency(tokens);

    const experienceLength = [
      interpreter.workExperience,
      interpreter.otherDetails,
      interpreter.projectContext
    ]
      .filter(Boolean)
      .map((text) => text.length)
      .reduce((sum, length) => sum + length, 0);
    if (experienceLength > maxExperienceLength) {
      maxExperienceLength = experienceLength;
    }

    Object.entries(interpreter.industryTokenMap || {}).forEach(([key, value]) => {
      const numericValue = typeof value === 'number' ? value : parseFloat(value || '0');
      if (!Number.isFinite(numericValue)) return;
      if (!maxIndustryValueByKey[key] || numericValue > maxIndustryValueByKey[key]) {
        maxIndustryValueByKey[key] = numericValue;
      }
    });

    return {
      ...interpreter,
      tokens,
      freq,
      experienceLength
    };
  });

  return {
    profiles,
    stats: {
      maxIndustryValueByKey,
      maxExperienceLength: Math.max(maxExperienceLength, 1)
    }
  };
}

const rawInterpreters = loadInterpreterData();
const { profiles: interpreterProfiles, stats } = createInterpreterProfiles(rawInterpreters);

function extractIndustryMatches(interpreter, selectedIndustries = []) {
  const matches = [];
  selectedIndustries.forEach((industry) => {
    const industryKey = INDUSTRY_KEY_MAP[industry] || INDUSTRY_KEY_MAP[industry.replace('블록체인/가상자산', '블록체인/가상화자산')];
    if (!industryKey) return;
    const rawValue = interpreter.industryTokenMap?.[industryKey];
    const numericValue = typeof rawValue === 'number' ? rawValue : parseFloat(rawValue || '0');
    if (!Number.isFinite(numericValue)) return;
    const normalized = numericValue / (stats.maxIndustryValueByKey[industryKey] || 1);
    if (normalized > 0) {
      matches.push({
        industry,
        normalizedScore: Math.min(normalized, 1)
      });
    }
  });
  return matches;
}

function matchByKeywords(text, keywords = []) {
  if (!text) return false;
  const lowerText = text.toLowerCase();
  return keywords.some((keyword) => lowerText.includes(keyword.toLowerCase()));
}

function countLanguageMatches(interpreter, languages = []) {
  const text = `${interpreter.profileText} ${interpreter.specializationTags.join(' ')}`;
  const matches = [];
  languages.forEach((language) => {
    const keywords = LANGUAGE_KEYWORDS[language] || [language];
    if (matchByKeywords(text, keywords)) {
      matches.push(language);
    }
  });
  return matches;
}

function countTypeMatches(interpreter, interpretationTypes = []) {
  const text = `${interpreter.profileText} ${interpreter.specializationTags.join(' ')}`;
  const matches = [];
  interpretationTypes.forEach((type) => {
    const keywords = INTERPRETATION_KEYWORDS[type] || [type];
    if (matchByKeywords(text, keywords)) {
      matches.push(type);
    }
  });
  return matches;
}

const { exec } = require('child_process');
const path = require('path');

async function recommendInterpreters(payload = {}) {
  const {
    eventType = '',
    interpretationTypes = [],
    languages = [],
    industries = [],
    priorities = [],
    additionalRequests = '',
    requiredPeople // This is needed for final selection count
  } = payload;

  const queryText = [
    eventType,
    industries.join(' '),
    interpretationTypes.join(' '),
    languages.join(' '),
    priorities.join(' '),
    additionalRequests
  ]
    .filter(Boolean)
    .join(' ');

  const queryTokens = tokenize(queryText);
  const queryFreq = buildFrequency(queryTokens);

  let candidates = interpreterProfiles;

  if (industries.length > 0) {
    const industryFiltered = candidates.filter((interpreter) => extractIndustryMatches(interpreter, industries).length > 0);
    if (industryFiltered.length > 0) {
      candidates = industryFiltered;
    }
  }

  if (languages.length > 0) {
    const languageFiltered = candidates.filter((interpreter) => countLanguageMatches(interpreter, languages).length > 0);
    if (languageFiltered.length > 0) {
      candidates = languageFiltered;
    }
  }

  if (interpretationTypes.length > 0) {
    const typeFiltered = candidates.filter((interpreter) => countTypeMatches(interpreter, interpretationTypes).length > 0);
    if (typeFiltered.length > 0) {
      candidates = typeFiltered;
    }
  }

  const weights = priorities.length > 0 ? PRIORITY_WEIGHTS.slice(0, priorities.length) : PRIORITY_WEIGHTS.slice(0, 3);
  const normalizedWeights = (() => {
    const targetWeights = priorities.length > 0 ? weights : [0.4, 0.35, 0.25];
    const total = targetWeights.reduce((sum, value) => sum + value, 0);
    return targetWeights.map((value) => value / total);
  })();

  const effectivePriorities = priorities.length > 0 ? priorities : [
    '전문성(Expertise) : 주제 지식 및 전문 용어 이해도',
    '신뢰성(Reliability) : 협업 태도, 일정 준수 능력',
    '타깃업계평가(Target Industry Fit) : 동종업계 이전 클라이언트의 피드백'
  ];

  const scoredCandidates = candidates.map((interpreter) => {
    const industryMatches = extractIndustryMatches(interpreter, industries);
    const languageMatches = countLanguageMatches(interpreter, languages);
    const typeMatches = countTypeMatches(interpreter, interpretationTypes);

    const industryScore = industryMatches.length > 0
      ? industryMatches.reduce((sum, match) => sum + match.normalizedScore, 0) / industryMatches.length
      : industries.length > 0 ? 0 : 0.5;

    const similarityScore = cosineSimilarity(interpreter.freq, queryFreq);

    const experienceScore = interpreter.experienceLength / stats.maxExperienceLength;

    const clientRatingScore = ratingToScore(interpreter.clientFeedbackRating);
    const comlabRatingScore = ratingToScore(interpreter.comlabFeedbackRating);
    const ratingScore = (clientRatingScore + comlabRatingScore) / 2;

    const languageMatchScore = languages.length > 0 ? (languageMatches.length / languages.length) : 1;
    const typeMatchScore = interpretationTypes.length > 0 ? (typeMatches.length / interpretationTypes.length) : 1;

    const metrics = {
      expertise: (industryScore + similarityScore + experienceScore) / 3,
      accuracy: ratingScore,
      experience: experienceScore,
      reliability: (ratingScore + Math.min(languageMatchScore, 1)) / 2,
      targetFit: industryScore
    };

    const priorityBreakdown = {};

    const priorityScore = effectivePriorities.reduce((sum, priority, index) => {
      const key = PRIORITY_KEY_MAP[priority];
      if (!key || metrics[key] === undefined) {
        priorityBreakdown[priority] = 0.5;
        return sum + normalizedWeights[index] * 0.5;
      }
      const value = metrics[key];
      priorityBreakdown[priority] = value;
      return sum + normalizedWeights[index] * value;
    }, 0);

    const finalScore = priorityScore + 0.1 * languageMatchScore + 0.05 * typeMatchScore;

    const reasons = [];
    if (industryMatches.length > 0) {
      reasons.push(`산업 분야 매칭: ${industryMatches.map((match) => `${match.industry}(${(match.normalizedScore * 100).toFixed(0)}%)`).join(', ')}`);
    }
    if (languageMatches.length > 0) {
      reasons.push(`통역 가능 언어: ${languageMatches.join(', ')}`);
    }
    if (interpretationTypes.length > 0 && typeMatches.length > 0) {
      reasons.push(`통역 유형 경험: ${typeMatches.join(', ')}`);
    }
    if (clientRatingScore > 0.6 || comlabRatingScore > 0.6) {
      reasons.push(`고객/인터널 평가: ${interpreter.clientFeedbackRating || '-'}, ${interpreter.comlabFeedbackRating || '-'}`);
    }

    return {
      talentId: interpreter.talentId,
      name: interpreter.name,
      score: Number(finalScore.toFixed(4)),
      priorityScore: Number(priorityScore.toFixed(4)),
      industryScore: Number(industryScore.toFixed(4)),
      similarityScore: Number(similarityScore.toFixed(4)),
      experienceScore: Number(experienceScore.toFixed(4)),
      languageMatchScore: Number(languageMatchScore.toFixed(4)),
      typeMatchScore: Number(typeMatchScore.toFixed(4)),
      ratingScore: Number(ratingScore.toFixed(4)),
      priorityBreakdown,
      matchedIndustries: industryMatches.map((match) => match.industry),
      matchedLanguages: languageMatches,
      matchedInterpretationTypes: typeMatches,
      reasons,
      profile: {
        education: interpreter.education,
        workExperience: interpreter.workExperience,
        certifications: interpreter.certifications,
        otherDetails: interpreter.otherDetails,
        projectContext: interpreter.projectContext,
        clientFeedbackText: interpreter.clientFeedbackText,
        comlabFeedbackText: interpreter.comlabFeedbackText,
        specializationTags: interpreter.specializationTags
      }
    };
  });

  const sorted = scoredCandidates
    .sort((a, b) => b.score - a.score);

  // Select (requiredPeople + 2) interpreters
  const finalSelectionCount = requiredPeople + 2;
  const selectedInterpreters = sorted.slice(0, finalSelectionCount);

  if (selectedInterpreters.length === 0) {
    return { reportHtml: "<!-- No interpreters found for the given criteria. -->" };
  }

  const pythonScriptPath = path.join(__dirname, '../../ai-services/recommendation/llm_report_generator.py');
  const allReportHtmls = [];

  for (let i = 0; i < selectedInterpreters.length; i++) {
    const interpreter = selectedInterpreters[i];
    const isPrimary = (i === 0); // First one is primary

    const interpreterDataJson = JSON.stringify(interpreter.profile); // Pass the profile data
    
    const command = `python3 ${pythonScriptPath} \
      --interpreter_data '${interpreterDataJson}' \
      --project_description "${additionalRequests}" \
      --is_primary "${isPrimary}" \
      --output_format "html"`;

    console.log(`Executing Python script for ${interpreter.name}: ${command}`);

    try {
      const { stdout, stderr } = await new Promise((resolve, reject) => {
        exec(command, (error, stdout, stderr) => {
          if (error) {
            console.error(`exec error for ${interpreter.name}: $Failed to edit, 0 occurrences found for old_string (function recommendInterpreters(payload = {}) {\n  const {\n    eventType = '',\n    interpretationTypes = [],\n    languages = [],\n    industries = [],\n    priorities = [],\n    additionalRequests = ''\n  } = payload;\n\n  const queryText = [\n    eventType,\n    industries.join(' '),\n    interpretationTypes.join(' '),\n    languages.join(' '),\n    priorities.join(' '),\n    additionalRequests\n  ]\n    .filter(Boolean)\n    .join(' ');\n\n  const queryTokens = tokenize(queryText);\n  const queryFreq = buildFrequency(queryTokens);\n\n  let candidates = interpreterProfiles;\n\n  if (industries.length > 0) {\n    const industryFiltered = candidates.filter((interpreter) => extractIndustryMatches(interpreter, industries).length > 0);\n    if (industryFiltered.length > 0) {\n      candidates = industryFiltered;\n    }\n  }\n\n  if (languages.length > 0) {\n    const languageFiltered = candidates.filter((interpreter) => countLanguageMatches(interpreter, languages).length > 0);\n    if (languageFiltered.length > 0) {\n      candidates = languageFiltered;\n    }\n  }\n\n  if (interpretationTypes.length > 0) {\n    const typeFiltered = candidates.filter((interpreter) => countTypeMatches(interpreter, interpretationTypes).length > 0);\n    if (typeFiltered.length > 0) {\n      candidates = typeFiltered;\n    }\n  }\n\n  const weights = priorities.length > 0 ? PRIORITY_WEIGHTS.slice(0, priorities.length) : PRIORITY_WEIGHTS.slice(0, 3);\n  const normalizedWeights = (() => {\n    const targetWeights = priorities.length > 0 ? weights : [0.4, 0.35, 0.25];\n    const total = targetWeights.reduce((sum, value) => sum + value, 0);\n    return targetWeights.map((value) => value / total);\n  })();\n\n  const effectivePriorities = priorities.length > 0 ? priorities : [\n    '전문성(Expertise) : 주제 지식 및 전문 용어 이해도',\n    '신뢰성(Reliability) : 협업 태도, 일정 준수 능력',\n    '타깃업계평가(Target Industry Fit) : 동종업계 이전 클라이언트의 피드백'\n  ];\n\n  const scoredCandidates = candidates.map((interpreter) => {\n    const industryMatches = extractIndustryMatches(interpreter, industries);\n    const languageMatches = countLanguageMatches(interpreter, languages);\n    const typeMatches = countTypeMatches(interpreter, interpretationTypes);\n\n    const industryScore = industryMatches.length > 0\n      ? industryMatches.reduce((sum, match) => sum + match.normalizedScore, 0) / industryMatches.length\n      : industries.length > 0 ? 0 : 0.5;\n\n    const similarityScore = cosineSimilarity(interpreter.freq, queryFreq);\n\n    const experienceScore = interpreter.experienceLength / stats.maxExperienceLength;\n\n    const clientRatingScore = ratingToScore(interpreter.clientFeedbackRating);\n    const comlabRatingScore = ratingToScore(interpreter.comlabFeedbackRating);\n    const ratingScore = (clientRatingScore + comlabRatingScore) / 2;\n\n    const languageMatchScore = languages.length > 0 ? (languageMatches.length / languages.length) : 1;\n    const typeMatchScore = interpretationTypes.length > 0 ? (typeMatches.length / interpretationTypes.length) : 1;\n\n    const metrics = {\n      expertise: (industryScore + similarityScore + experienceScore) / 3,\n      accuracy: ratingScore,\n      experience: experienceScore,\n      reliability: (ratingScore + Math.min(languageMatchScore, 1)) / 2,\n      targetFit: industryScore\n    };\n\n    const priorityBreakdown = {};\n\n    const priorityScore = effectivePriorities.reduce((sum, priority, index) => {\n      const key = PRIORITY_KEY_MAP[priority];\n      if (!key || metrics[key] === undefined) {\n        priorityBreakdown[priority] = 0.5;\n        return sum + normalizedWeights[index] * 0.5;\n      }\n      const value = metrics[key];\n      priorityBreakdown[priority] = value;\n      return sum + normalizedWeights[index] * value;\n    }, 0);\n\n    const finalScore = priorityScore + 0.1 * languageMatchScore + 0.05 * typeMatchScore;\n\n    const reasons = [];\n    if (industryMatches.length > 0) {\n      reasons.push(`산업 분야 매칭: ${industryMatches.map((match) => `${match.industry}(${(match.normalizedScore * 100).toFixed(0)}%)`).join(', ')}`);\n    }\n    if (languageMatches.length > 0) {\n      reasons.push(`통역 가능 언어: ${languageMatches.join(', ')}`);\n    }\n    if (interpretationTypes.length > 0 && typeMatches.length > 0) {\n      reasons.push(`통역 유형 경험: ${typeMatches.join(', ')}`);\n    }\n    if (clientRatingScore > 0.6 || comlabRatingScore > 0.6) {\n      reasons.push(`고객/인터널 평가: ${interpreter.clientFeedbackRating || '-'}, ${interpreter.comlabFeedbackRating || '-'}`);\n    }\n\n    return {\n      talentId: interpreter.talentId,\n      name: interpreter.name,\n      score: Number(finalScore.toFixed(4)),\n      priorityScore: Number(priorityScore.toFixed(4)),\n      industryScore: Number(industryScore.toFixed(4)),\n      similarityScore: Number(similarityScore.toFixed(4)),\n      experienceScore: Number(experienceScore.toFixed(4)),\n      languageMatchScore: Number(languageMatchScore.toFixed(4)),\n      typeMatchScore: Number(typeMatchScore.toFixed(4)),\n      ratingScore: Number(ratingScore.toFixed(4)),\n      priorityBreakdown,\n      matchedIndustries: industryMatches.map((match) => match.industry),\n      matchedLanguages: languageMatches,\n      matchedInterpretationTypes: typeMatches,\n      reasons,\n      profile: {\n        education: interpreter.education,\n        workExperience: interpreter.workExperience,\n        certifications: interpreter.certifications,\n        otherDetails: interpreter.otherDetails,\n        projectContext: interpreter.projectContext,\n        clientFeedbackText: interpreter.clientFeedbackText,\n        comlabFeedbackText: interpreter.comlabFeedbackText,\n        specializationTags: interpreter.specializationTags\n      }\n    };\n  });\n\n  const sorted = scoredCandidates\n    .sort((a, b) => b.score - a.score)\n    .slice(0, 5);\n\n  return {\n    totalCandidates: interpreterProfiles.length,\n    filteredCandidates: candidates.length,\n    recommendations: sorted.slice(0, 2),\n    rankedCandidates: sorted\n  };\n}). Original old_string was (function recommendInterpreters(payload = {}) {\n  const {\n    eventType = '',\n    interpretationTypes = [],\n    languages = [],\n    industries = [],\n    priorities = [],\n    additionalRequests = ''\n  } = payload;\n\n  const queryText = [\n    eventType,\n    industries.join(' '),\n    interpretationTypes.join(' '),\n    languages.join(' '),\n    priorities.join(' '),\n    additionalRequests\n  ]\n    .filter(Boolean)\n    .join(' ');\n\n  const queryTokens = tokenize(queryText);\n  const queryFreq = buildFrequency(queryTokens);\n\n  let candidates = interpreterProfiles;\n\n  if (industries.length > 0) {\n    const industryFiltered = candidates.filter((interpreter) => extractIndustryMatches(interpreter, industries).length > 0);\n    if (industryFiltered.length > 0) {\n      candidates = industryFiltered;\n    }\n  }\n\n  if (languages.length > 0) {\n    const languageFiltered = candidates.filter((interpreter) => countLanguageMatches(interpreter, languages).length > 0);\n    if (languageFiltered.length > 0) {\n      candidates = languageFiltered;\n    }\n  }\n\n  if (interpretationTypes.length > 0) {\n    const typeFiltered = candidates.filter((interpreter) => countTypeMatches(interpreter, interpretationTypes).length > 0);\n    if (typeFiltered.length > 0) {\n      candidates = typeFiltered;\n    }\n  }\n\n  const weights = priorities.length > 0 ? PRIORITY_WEIGHTS.slice(0, priorities.length) : PRIORITY_WEIGHTS.slice(0, 3);\n  const normalizedWeights = (() => {\n    const targetWeights = priorities.length > 0 ? weights : [0.4, 0.35, 0.25];\n    const total = targetWeights.reduce((sum, value) => sum + value, 0);\n    return targetWeights.map((value) => value / total);\n  })();\n\n  const effectivePriorities = priorities.length > 0 ? priorities : [\n    '전문성(Expertise) : 주제 지식 및 전문 용어 이해도',\n    '신뢰성(Reliability) : 협업 태도, 일정 준수 능력',\n    '타깃업계평가(Target Industry Fit) : 동종업계 이전 클라이언트의 피드백'\n  ];\n\n  const scoredCandidates = candidates.map((interpreter) => {\n    const industryMatches = extractIndustryMatches(interpreter, industries);\n    const languageMatches = countLanguageMatches(interpreter, languages);\n    const typeMatches = countTypeMatches(interpreter, interpretationTypes);\n\n    const industryScore = industryMatches.length > 0\n      ? industryMatches.reduce((sum, match) => sum + match.normalizedScore, 0) / industryMatches.length\n      : industries.length > 0 ? 0 : 0.5;\n\n    const similarityScore = cosineSimilarity(interpreter.freq, queryFreq);\n\n    const experienceScore = interpreter.experienceLength / stats.maxExperienceLength;\n\n    const clientRatingScore = ratingToScore(interpreter.clientFeedbackRating);\n    const comlabRatingScore = ratingToScore(interpreter.comlabFeedbackRating);\n    const ratingScore = (clientRatingScore + comlabRatingScore) / 2;\n\n    const languageMatchScore = languages.length > 0 ? (languageMatches.length / languages.length) : 1;\n    const typeMatchScore = interpretationTypes.length > 0 ? (typeMatches.length / interpretationTypes.length) : 1;\n\n    const metrics = {\n      expertise: (industryScore + similarityScore + experienceScore) / 3,\n      accuracy: ratingScore,\n      experience: experienceScore,\n      reliability: (ratingScore + Math.min(languageMatchScore, 1)) / 2,\n      targetFit: industryScore\n    };\n\n    const priorityBreakdown = {};\n\n    const priorityScore = effectivePriorities.reduce((sum, priority, index) => {\n      const key = PRIORITY_KEY_MAP[priority];\n      if (!key || metrics[key] === undefined) {\n        priorityBreakdown[priority] = 0.5;\n        return sum + normalizedWeights[index] * 0.5;\n      }\n      const value = metrics[key];\n      priorityBreakdown[priority] = value;\n      return sum + normalizedWeights[index] * value;\n    }, 0);\n\n    const finalScore = priorityScore + 0.1 * languageMatchScore + 0.05 * typeMatchScore;\n\n    const reasons = [];\n    if (industryMatches.length > 0) {\n      reasons.push(`산업 분야 매칭: ${industryMatches.map((match) => `${match.industry}(${(match.normalizedScore * 100).toFixed(0)}%)`).join(', ')}`);\n    }\n    if (languageMatches.length > 0) {\n      reasons.push(`통역 가능 언어: ${languageMatches.join(', ')}`);\n    }\n    if (interpretationTypes.length > 0 && typeMatches.length > 0) {\n      reasons.push(`통역 유형 경험: ${typeMatches.join(', ')}`);\n    }\n    if (clientRatingScore > 0.6 || comlabRatingScore > 0.6) {\n      reasons.push(`고객/인터널 평가: ${interpreter.clientFeedbackRating || '-'}, ${interpreter.comlabFeedbackRating || '-'}`);\n    }\n\n    return {\n      talentId: interpreter.talentId,\n      name: interpreter.name,\n      score: Number(finalScore.toFixed(4)),\n      priorityScore: Number(priorityScore.toFixed(4)),\n      industryScore: Number(industryScore.toFixed(4)),\n      similarityScore: Number(similarityScore.toFixed(4)),\n      experienceScore: Number(experienceScore.toFixed(4)),\n      languageMatchScore: Number(languageMatchScore.toFixed(4)),\n      typeMatchScore: Number(typeMatchScore.toFixed(4)),\n      ratingScore: Number(ratingScore.toFixed(4)),\n      priorityBreakdown,\n      matchedIndustries: industryMatches.map((match) => match.industry),\n      matchedLanguages: languageMatches,\n      matchedInterpretationTypes: typeMatches,\n      reasons,\n      profile: {\n        education: interpreter.education,\n        workExperience: interpreter.workExperience,\n        certifications: interpreter.certifications,\n        otherDetails: interpreter.otherDetails,\n        projectContext: interpreter.projectContext,\n        clientFeedbackText: interpreter.clientFeedbackText,\n        comlabFeedbackText: interpreter.comlabFeedbackText,\n        specializationTags: interpreter.specializationTags\n      }\n    };\n  });\n\n  const sorted = scoredCandidates\n    .sort((a, b) => b.score - a.score)\n    .slice(0, 5);\n\n  return {\n    totalCandidates: interpreterProfiles.length,\n    filteredCandidates: candidates.length,\n    recommendations: sorted.slice(0, 2),\n    rankedCandidates: sorted\n  };\n}) in /home/ec2-user/environment/AWS_IP_Communilab/Draft_3rd/backend/api/src/services/recommendationService.js. No edits made. The exact text in old_string was not found. Ensure you're not escaping content incorrectly and check whitespace, indentation, and context. Use read_file tool to verify.`);
            console.error(`stderr: ${stderr}`);
            return reject(new Error(`Python script execution failed for ${interpreter.name}: ${error.message}\nStderr: ${stderr}`));
          }
          if (stderr) {
            console.warn(`Python script stderr for ${interpreter.name}: ${stderr}`);
          }
          resolve({ stdout, stderr });
        });
      });
      allReportHtmls.push(stdout);
    } catch (error) {
      console.error(`Failed to generate report for ${interpreter.name}:`, error);
      // Continue with other interpreters even if one fails
      allReportHtmls.push(`<!-- Error generating report for ${interpreter.name}: ${error.message} -->`);
    }
  }

  // Combine all individual HTML reports into one
  // This is a very basic concatenation. A more sophisticated approach would involve
  // parsing the HTML and inserting content into a single template.
  const combinedHtml = `
    <!DOCTYPE html>
    <html lang="ko">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>통역사 추천 보고서</title>
        <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
        <style>
            body { font-family: 'Noto Sans KR', sans-serif; line-height: 1.6; margin: 0; padding: 20px; background-color: #f5f5f5; }
            .container { max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
            .header { text-align: center; border-bottom: 3px solid #01135d; padding-bottom: 20px; margin-bottom: 30px; }
            .header h1 { color: #01135d; margin: 0; font-size: 2.2em; }
            .header .subtitle { color: #7f8c8d; font-size: 1.1em; margin-top: 10px; }
            .section { margin-bottom: 30px; }
            .section-title { background: #34495e; color: white; padding: 10px 20px; margin: 20px 0 15px 0; border-radius: 5px; font-weight: bold; font-size: 1.2em; }
            .llm-content { background: #f8f9fa; padding: 20px; border-radius: 8px; border-left: 4px solid #01135D; margin: 15px 0; white-space: pre-line; font-size: 1.1em; line-height: 1.6; }
            .recommendation-header { display: flex; align-items: center; gap: 15px; margin-bottom: 20px; }
            .rank-badge { display: inline-block; width: 40px; height: 40px; border-radius: 50%; background-color: #01135D; color: white; text-align: center; line-height: 40px; font-weight: bold; font-size: 1.2em; }
            .recommendation-title { margin: 0; font-size: 1.8em; color: #01135D; }
            .score-table { width: 100%; border-collapse: collapse; margin-top: 20px; }
            .score-table th, .score-table td { border: 1px solid #ddd; padding: 12px; text-align: left; }
            .score-table th { background-color: #f8f9fa; font-weight: bold; }
            .score-cell { font-weight: bold; color: #01135D; }
            .flex-container { display: flex; justify-content: space-between; align-items: stretch; gap: 30px; margin: 30px 0; }
            .chart-section { flex: 1; max-width: 500px; display: flex; flex-direction: column; }
            .scores-section { flex: 1; max-width: 500px; }
            .footer { text-align: center; color: #7f8c8d; font-size: 0.9em; margin-top: 40px; padding-top: 20px; border-top: 1px solid #ecf0f1; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>핵심인력 추천 보고서</h1>
                <div class="subtitle">프로젝트: ${additionalRequests} - ${new Date().toLocaleString()}</div>           
            </div>
            <div class="section"><div class="section-title">개요</div><div class="llm-content">본 보고서는 프로젝트 요구사항에 따라 최적의 통역사를 추천합니다.</div></div>
            ${allReportHtmls.join('')}
            <div class="footer">
                <p>이 보고서는 AWS Bedrock Claude Sonnet 3.5을 활용하여 완전 자동 생성되었습니다.<br>
                생성 일시: ${new Date().toLocaleString()} | 모델: Claude-3-5-Sonnet</p>
            </div>
        </div>
    </body>
    </html>
  `;

  return {
    reportHtml: combinedHtml,
    metadata: {
      generatedAt: new Date().toISOString(),
      input: payload,
      selectedInterpreters: selectedInterpreters.map(i => i.name)
    },
  };
}
