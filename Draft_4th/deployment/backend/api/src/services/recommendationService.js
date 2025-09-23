const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');

const INTERPRETER_DATA_PATH = path.join(__dirname, '..', '..', 'data', 'interpreters.json');
const PYTHON_EXEC = process.env.PYTHON_PATH || 'python3';
const FAISS_RANKER_PATH = path.join(__dirname, '..', '..', 'python', 'faiss_ranker.py');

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
  '영어': ['영어', 'english', 'en', 'eng', '한-영', '영-한'],
  '중국어': ['중국어', '중문', 'mandarin', 'zh', '한-중', '중-한'],
  '일본어': ['일본어', 'japanese', 'ja', 'jp', '한-일', '일-한'],
  '스페인어': ['스페인어', 'spanish', 'es', '한-스', '스-한'],
  '러시아어': ['러시아어', 'russian', 'ru', '한-러', '러-한'],
  '프랑스어': ['프랑스어', 'french', 'fr', '한-프', '프-한'],
  '독일어': ['독일어', 'german', 'de', '한-독', '독-한'],
  '베트남어': ['베트남어', 'vietnamese', 'vi', '한-베', '베-한'],
  '아랍어': ['아랍어', 'arabic', 'ar', '한-아', '아-한'],
  '대만어': ['대만어', '타이완어', 'taiwanese', 'zh-tw'],
  '이탈리아어': ['이탈리아어', 'italian', 'it', '한-이', '이-한'],
  '포르투갈어': ['포르투갈어', 'portuguese', 'pt', '한-포', '포-한']
};

const INTERPRETATION_KEYWORDS = {
  '동시통역': ['동시통역', '동시 통역', 'simultaneous', 'sim'],
  '순차통역': ['순차통역', '순차 통역', 'consecutive', 'cons'],
  '위스퍼링': ['위스퍼링', 'whispering', 'whisper'],
  '전화통역': ['전화통역', '전화 통역', 'remote', 'phone'],
  '화상통역': ['화상통역', '화상 통역', 'video', 'remote video']
};

function runFaissRanking(queryText, candidateIds = [], topK = 20) {
  return new Promise((resolve) => {
    if (!queryText || !queryText.trim() || !candidateIds || candidateIds.length === 0) {
      resolve({});
      return;
    }

    const subprocess = spawn(PYTHON_EXEC, [FAISS_RANKER_PATH], {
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
      console.error('FAISS ranking process error:', error);
      resolve({});
    });

    subprocess.on('close', (code) => {
      if (code !== 0) {
        if (stderr.trim()) {
          console.error('FAISS ranking stderr:', stderr.trim());
        }
        resolve({});
        return;
      }

      try {
        const parsed = JSON.parse(stdout || '{}');
        const scores = {};
        (parsed.results || []).forEach((item) => {
          if (item && item.talentId) {
            scores[item.talentId] = Number(item.score) || 0;
          }
        });
        resolve(scores);
      } catch (parseError) {
        console.error('FAISS ranking parse error:', parseError);
        if (stderr.trim()) {
          console.error('FAISS ranking stderr:', stderr.trim());
        }
        resolve({});
      }
    });

    const payload = {
      query: queryText,
      candidate_ids: candidateIds,
      top_k: topK
    };

    subprocess.stdin.write(JSON.stringify(payload));
    subprocess.stdin.end();
  });
}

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

function toNormalizedArray(value) {
  if (Array.isArray(value)) {
    return value.filter((item) => typeof item === 'string' && item.trim().length > 0).map((item) => item.trim());
  }
  if (typeof value === 'string' && value.trim().length > 0) {
    return [value.trim()];
  }
  return [];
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
    const synonyms = LANGUAGE_KEYWORDS[language] || [language];
    if (matchByKeywords(text, synonyms)) {
      matches.push(language);
    }
  });
  return matches;
}

function countTypeMatches(interpreter, interpretationTypes = []) {
  const text = `${interpreter.profileText} ${interpreter.specializationTags.join(' ')}`;
  const matches = [];
  interpretationTypes.forEach((type) => {
    const synonyms = INTERPRETATION_KEYWORDS[type] || [type];
    if (matchByKeywords(text, synonyms)) {
      matches.push(type);
    }
  });
  return matches;
}

async function recommendInterpreters(payload = {}) {
  const {
    eventType = '',
    interpretationTypes = [],
    languages = [],
    industries = [],
    priorities = [],
    additionalRequests = '',
    requiredPeople
  } = payload;

  const normalizedLanguages = toNormalizedArray(languages);
  const normalizedInterpretationTypes = toNormalizedArray(interpretationTypes);
  const normalizedIndustries = toNormalizedArray(industries);
  const normalizedPriorities = toNormalizedArray(priorities);
  const safeRequiredPeople = Number.isFinite(requiredPeople) ? Number(requiredPeople) : 0;

  const queryText = [
    eventType,
    normalizedIndustries.join(' '),
    normalizedInterpretationTypes.join(' '),
    normalizedLanguages.join(' '),
    normalizedPriorities.join(' '),
    additionalRequests
  ]
    .filter(Boolean)
    .join(' ');

  const queryTokens = tokenize(queryText);
  const queryFreq = buildFrequency(queryTokens);

  let candidates = interpreterProfiles;

  if (normalizedIndustries.length > 0) {
    const industryFiltered = candidates.filter((interpreter) => extractIndustryMatches(interpreter, normalizedIndustries).length > 0);
    if (industryFiltered.length > 0) {
      candidates = industryFiltered;
    }
  }

  if (normalizedLanguages.length > 0) {
    const languageFiltered = candidates.filter((interpreter) => countLanguageMatches(interpreter, normalizedLanguages).length > 0);
    if (languageFiltered.length > 0) {
      candidates = languageFiltered;
    }
  }

  if (normalizedInterpretationTypes.length > 0) {
    const typeFiltered = candidates.filter((interpreter) => countTypeMatches(interpreter, normalizedInterpretationTypes).length > 0);
    if (typeFiltered.length > 0) {
      candidates = typeFiltered;
    }
  }

  const candidateTalentIds = candidates
    .map((interpreter) => interpreter.talentId)
    .filter((talentId) => typeof talentId === 'string' && talentId.trim().length > 0);

  const embeddingQuerySegments = [];
  if (normalizedPriorities.length > 0) {
    embeddingQuerySegments.push(normalizedPriorities.join(' -> '));
  }
  if (additionalRequests) {
    embeddingQuerySegments.push(additionalRequests);
  }
  const embeddingQueryText = embeddingQuerySegments.join(' | ') || queryText;

  let faissScores = {};
  try {
    const topK = Math.min(Math.max(20, candidateTalentIds.length), 200);
    faissScores = await runFaissRanking(embeddingQueryText, candidateTalentIds, topK);
  } catch (error) {
    console.error('FAISS ranking invocation failed:', error);
  }

  const weights = normalizedPriorities.length > 0 ? PRIORITY_WEIGHTS.slice(0, normalizedPriorities.length) : PRIORITY_WEIGHTS.slice(0, 3);
  const normalizedWeights = (() => {
    const targetWeights = normalizedPriorities.length > 0 ? weights : [0.4, 0.35, 0.25];
    const total = targetWeights.reduce((sum, value) => sum + value, 0);
    return targetWeights.map((value) => value / total);
  })();

  const effectivePriorities = normalizedPriorities.length > 0 ? normalizedPriorities : [
    '전문성(Expertise) : 주제 지식 및 전문 용어 이해도',
    '신뢰성(Reliability) : 협업 태도, 일정 준수 능력',
    '타깃업계평가(Target Industry Fit) : 동종업계 이전 클라이언트의 피드백'
  ];

  const scoredCandidates = candidates.map((interpreter) => {
    const industryMatches = extractIndustryMatches(interpreter, normalizedIndustries);
    const languageMatches = countLanguageMatches(interpreter, normalizedLanguages);
    const typeMatches = countTypeMatches(interpreter, normalizedInterpretationTypes);

    const industryScore = industryMatches.length > 0
      ? industryMatches.reduce((sum, match) => sum + match.normalizedScore, 0) / industryMatches.length
      : normalizedIndustries.length > 0 ? 0 : 0.5;

    const faissScore = faissScores[interpreter.talentId];
    const similarityScore = Number.isFinite(faissScore)
      ? faissScore
      : cosineSimilarity(interpreter.freq, queryFreq);

    const experienceScore = interpreter.experienceLength / stats.maxExperienceLength;

    const clientRatingScore = ratingToScore(interpreter.clientFeedbackRating);
    const comlabRatingScore = ratingToScore(interpreter.comlabFeedbackRating);
    const ratingScore = (clientRatingScore + comlabRatingScore) / 2;

    const languageMatchScore = normalizedLanguages.length > 0 ? (languageMatches.length / normalizedLanguages.length) : 1;
    const typeMatchScore = normalizedInterpretationTypes.length > 0 ? (typeMatches.length / normalizedInterpretationTypes.length) : 1;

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
    if (normalizedInterpretationTypes.length > 0 && typeMatches.length > 0) {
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

  const sorted = scoredCandidates.sort((a, b) => b.score - a.score);
  const finalSelectionCount = Math.max(2, safeRequiredPeople);
  const selected = sorted.slice(0, finalSelectionCount);

  return {
    totalCandidates: interpreterProfiles.length,
    filteredCandidates: candidates.length,
    recommendations: selected.slice(0, 2),
    rankedCandidates: selected
  };
}

module.exports = {
  recommendInterpreters
};
