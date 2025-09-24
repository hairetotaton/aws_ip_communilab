const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');

const INTERPRETER_DATA_PATH = path.join(__dirname, '..', '..', 'data', 'interpreters.json');
const PYTHON_EXEC = process.env.PYTHON_PATH || 'python3';
const FAISS_RANKER_PATH = path.join(__dirname, '..', '..', 'python', 'faiss_ranker.py');
const LLM_SCORER_PATH = path.join(__dirname, '..', '..', 'python', 'llm_attribute_scorer.py');

const RECENCY_DECAY_TAU = Number(process.env.RECENCY_DECAY_TAU || 3);
const SIMILARITY_BASE_WEIGHT = Number(process.env.SIMILARITY_BASE_WEIGHT || 1);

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

const ATTRIBUTE_WEIGHT_RULES = {
  expertise: { base: 1, ranks: [3, 2.5, 2, 1.5, 1.2] },
  accuracy: { base: 1, ranks: [3, 2.5, 2, 1.5, 1.2] },
  experience: { base: 1, ranks: [3, 2.5, 2, 1.5, 1.2] },
  reliability: { base: 1, ranks: [3, 2.5, 2, 1.5, 1.2] },
  targetFit: { base: 1, ranks: [3, 2.5, 2, 1.5, 1.2] }
};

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

function runLlmAttributeScoring(projectPayload = {}, interpreterPayloads = []) {
  return new Promise((resolve) => {
    if (!interpreterPayloads || interpreterPayloads.length === 0) {
      resolve({});
      return;
    }

    const bedrockFlag = (process.env.ENABLE_BEDROCK || '').toLowerCase();
    if (bedrockFlag === 'false' || bedrockFlag === '0' || bedrockFlag === 'off') {
      resolve({});
      return;
    }

    const subprocess = spawn(PYTHON_EXEC, [LLM_SCORER_PATH], {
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
      console.error('LLM attribute scoring process error:', error);
      resolve({});
    });

    subprocess.on('close', (code) => {
      if (code !== 0) {
        if (stderr.trim()) {
          console.error('LLM attribute scoring stderr:', stderr.trim());
        }
        resolve({});
        return;
      }

      try {
        const parsed = JSON.parse(stdout || '{}');
        const scores = {};
        (parsed.results || []).forEach((item) => {
          if (item && item.talentId) {
            scores[item.talentId] = item;
          }
        });
        resolve(scores);
      } catch (parseError) {
        console.error('LLM attribute scoring parse error:', parseError);
        if (stderr.trim()) {
          console.error('LLM attribute scoring stderr:', stderr.trim());
        }
        resolve({});
      }
    });

    const payload = {
      project: projectPayload,
      interpreters: interpreterPayloads
    };

    subprocess.stdin.write(JSON.stringify(payload));
    subprocess.stdin.end();
  });
}

function calculateAttributeWeights(priorities = []) {
  const weights = {};
  const normalizedPriorityKeys = Array.isArray(priorities) ? priorities.filter((value) => PRIORITY_KEY_MAP[value]) : [];

  Object.entries(PRIORITY_KEY_MAP).forEach(([priorityLabel, attributeKey]) => {
    const rule = ATTRIBUTE_WEIGHT_RULES[attributeKey] || { base: 1, ranks: [] };
    let weight = rule.base;
    const rankIndex = normalizedPriorityKeys.findIndex((item) => item === priorityLabel);
    if (rankIndex >= 0 && rule.ranks && rule.ranks[rankIndex]) {
      weight = rule.ranks[rankIndex];
    }
    weights[attributeKey] = weight;
  });

  return weights;
}

function buildUnifiedProfileText(interpreter = {}) {
  const segments = [];
  const append = (label, value) => {
    if (typeof value === 'string' && value.trim().length > 0) {
      segments.push(`${label}: ${value.trim()}`);
    }
  };

  append('핵심 요약', interpreter.profileText);
  append('전문 분야 태그', Array.isArray(interpreter.specializationTags) ? interpreter.specializationTags.join(', ') : '');
  append('학력', interpreter.education);
  append('자격증', interpreter.certifications);
  append('주요 경력', interpreter.workExperience);
  append('프로젝트 맥락', interpreter.projectContext);
  append('기타 상세', interpreter.otherDetails);
  append('고객 피드백', interpreter.clientFeedbackText);
  append('커뮤니랩 피드백', interpreter.comlabFeedbackText);

  return segments.join('\n\n');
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

function resolveIndustryKey(industry) {
  if (typeof industry !== 'string' || industry.trim().length === 0) {
    return null;
  }
  return (
    INDUSTRY_KEY_MAP[industry] ||
    INDUSTRY_KEY_MAP[industry.replace('블록체인/가상자산', '블록체인/가상화자산')] ||
    null
  );
}

function extractIndustryMatches(interpreter, selectedIndustries = []) {
  const matches = [];
  selectedIndustries.forEach((industry) => {
    const industryKey = resolveIndustryKey(industry);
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
    const recognizedIndustries = normalizedIndustries.filter((industry) => resolveIndustryKey(industry));
    const industryFiltered = candidates.filter((interpreter) => {
      const matches = extractIndustryMatches(interpreter, normalizedIndustries);
      if (matches.length === 0) return false;
      if (recognizedIndustries.length === 0) return true;
      const matchedIndustrySet = new Set(matches.map((item) => item.industry));
      return recognizedIndustries.every((industry) => matchedIndustrySet.has(industry));
    });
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

  const attributeWeights = calculateAttributeWeights(normalizedPriorities);
  const referenceYear = new Date().getFullYear();

  const candidateInsights = candidates.map((interpreter) => {
    const industryMatches = extractIndustryMatches(interpreter, normalizedIndustries);
    const languageMatches = countLanguageMatches(interpreter, normalizedLanguages);
    const typeMatches = countTypeMatches(interpreter, normalizedInterpretationTypes);

    const industryScore = industryMatches.length > 0
      ? industryMatches.reduce((sum, match) => sum + match.normalizedScore, 0) / industryMatches.length
      : normalizedIndustries.length > 0 ? 0 : 0.5;

    const faissScore = faissScores[interpreter.talentId];
    const fallbackSimilarity = cosineSimilarity(interpreter.freq, queryFreq);
    const similarityUnit = Number.isFinite(faissScore)
      ? Math.min(Math.max(faissScore, 0), 1)
      : Math.min(Math.max(fallbackSimilarity, 0), 1);
    const similarityScore = similarityUnit * 100;

    const experienceScoreNormalized = interpreter.experienceLength / stats.maxExperienceLength;

    const clientRatingScore = ratingToScore(interpreter.clientFeedbackRating);
    const comlabRatingScore = ratingToScore(interpreter.comlabFeedbackRating);
    const ratingScoreNormalized = (clientRatingScore + comlabRatingScore) / 2;

    const languageMatchScoreNormalized = normalizedLanguages.length > 0
      ? Math.min(languageMatches.length / normalizedLanguages.length, 1)
      : 1;
    const typeMatchScoreNormalized = normalizedInterpretationTypes.length > 0
      ? Math.min(typeMatches.length / normalizedInterpretationTypes.length, 1)
      : 1;

    const unifiedProfileText = buildUnifiedProfileText(interpreter);

    return {
      interpreter,
      industryMatches,
      languageMatches,
      typeMatches,
      industryScore,
      similarityUnit,
      similarityScore,
      experienceScoreNormalized,
      ratingScoreNormalized,
      languageMatchScoreNormalized,
      typeMatchScoreNormalized,
      unifiedProfileText
    };
  });

  const interpreterPayloads = candidateInsights.map((item) => ({
    talentId: item.interpreter.talentId,
    name: item.interpreter.name,
    languages: item.languageMatches,
    interpretationTypes: item.typeMatches,
    industryMatches: item.industryMatches,
    primarySpecializations: item.interpreter.specializationTags || [],
    clientFeedbackRating: item.interpreter.clientFeedbackRating || '',
    comlabFeedbackRating: item.interpreter.comlabFeedbackRating || '',
    profileSummary: item.unifiedProfileText,
    similarityScore: Number(item.similarityScore.toFixed(4)),
    ratingScoreApprox: Number((item.ratingScoreNormalized * 100).toFixed(2))
  }));

  const projectPayload = {
    eventType,
    industries: normalizedIndustries,
    languages: normalizedLanguages,
    interpretationTypes: normalizedInterpretationTypes,
    priorities: normalizedPriorities,
    attributeWeights,
    similarityWeight: SIMILARITY_BASE_WEIGHT,
    additionalRequests,
    projectDescription: queryText,
    referenceYear,
    tau: RECENCY_DECAY_TAU
  };

  const llmScores = await runLlmAttributeScoring(projectPayload, interpreterPayloads);

  const scoredCandidates = candidateInsights.map((item) => {
    const { interpreter } = item;
    const llmResult = llmScores[interpreter.talentId] || {};
    const llmScoresObj = llmResult.scores || {};
    const explanations = llmResult.explanations || {};
    const decayFactor = Number(llmResult.decay_factor);

    const fallbackAttributeScores = {
      expertise: ((item.industryScore + item.similarityUnit) / 2) * 100,
      experience: item.experienceScoreNormalized * 100,
      reliability: ((item.ratingScoreNormalized + item.languageMatchScoreNormalized) / 2) * 100,
      accuracy: item.ratingScoreNormalized * 100,
      targetFit: item.industryScore * 100
    };

    const clampScore = (value, fallback) => {
      const numeric = Number(value);
      if (Number.isFinite(numeric)) {
        return Math.min(Math.max(numeric, 0), 100);
      }
      return Math.min(Math.max(fallback, 0), 100);
    };

    const attributeScores = {
      expertise: clampScore(llmScoresObj.expertise_score, fallbackAttributeScores.expertise),
      experience: clampScore(llmScoresObj.experience_score, fallbackAttributeScores.experience),
      reliability: clampScore(llmScoresObj.reliability_score, fallbackAttributeScores.reliability),
      accuracy: clampScore(llmScoresObj.accuracy_score, fallbackAttributeScores.accuracy),
      targetFit: clampScore(llmScoresObj.target_industry_fit_score, fallbackAttributeScores.targetFit)
    };

    const weightedAttributeSum = Object.entries(attributeScores).reduce((sum, [key, value]) => (
      sum + (attributeWeights[key] || 1) * value
    ), 0);

    const rawScore = weightedAttributeSum + (SIMILARITY_BASE_WEIGHT * item.similarityScore);

    const reasonLines = [];
    if (item.industryMatches.length > 0) {
      reasonLines.push(`산업 분야 매칭: ${item.industryMatches.map((match) => `${match.industry}(${(match.normalizedScore * 100).toFixed(0)}%)`).join(', ')}`);
    }
    if (item.languageMatches.length > 0) {
      reasonLines.push(`통역 가능 언어: ${item.languageMatches.join(', ')}`);
    }
    if (normalizedInterpretationTypes.length > 0 && item.typeMatches.length > 0) {
      reasonLines.push(`통역 유형 경험: ${item.typeMatches.join(', ')}`);
    }
    const llmReasonValues = Object.values(explanations).filter((text) => typeof text === 'string' && text.trim().length > 0);
    if (llmReasonValues.length > 0) {
      reasonLines.push(...llmReasonValues);
    }

    const priorityBreakdown = {};
    Object.entries(PRIORITY_KEY_MAP).forEach(([priorityLabel, attributeKey]) => {
      priorityBreakdown[priorityLabel] = Number(attributeScores[attributeKey]?.toFixed(2)) || 0;
    });

    return {
      talentId: interpreter.talentId,
      name: interpreter.name,
      rawScore: Number(rawScore.toFixed(4)),
      score: 0,
      attributeScores: {
        expertise: Number(attributeScores.expertise.toFixed(2)),
        experience: Number(attributeScores.experience.toFixed(2)),
        reliability: Number(attributeScores.reliability.toFixed(2)),
        accuracy: Number(attributeScores.accuracy.toFixed(2)),
        targetFit: Number(attributeScores.targetFit.toFixed(2))
      },
      similarityScore: Number(item.similarityScore.toFixed(4)),
      experienceRecencyDecay: Number.isFinite(decayFactor) ? Number(decayFactor.toFixed(4)) : 1,
      languageMatchScore: Number(item.languageMatchScoreNormalized.toFixed(4)),
      typeMatchScore: Number(item.typeMatchScoreNormalized.toFixed(4)),
      industryScore: Number(item.industryScore.toFixed(4)),
      experienceScore: Number((item.experienceScoreNormalized * 100).toFixed(2)),
      ratingScore: Number((item.ratingScoreNormalized * 100).toFixed(2)),
      priorityBreakdown,
      matchedIndustries: item.industryMatches.map((match) => match.industry),
      matchedLanguages: item.languageMatches,
      matchedInterpretationTypes: item.typeMatches,
      reasons: reasonLines,
      explanations,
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

  const maxRawScore = scoredCandidates.reduce((max, candidate) => Math.max(max, candidate.rawScore), 0);
  const normalizedCandidates = scoredCandidates.map((candidate) => {
    const normalizedScore = maxRawScore > 0 ? (candidate.rawScore / maxRawScore) * 100 : 0;
    return {
      ...candidate,
      score: Number(normalizedScore.toFixed(4))
    };
  });

  const sorted = normalizedCandidates.sort((a, b) => b.score - a.score);

  console.log(
    `통역사 추천 필터 요약: 전체 ${interpreterProfiles.length}명 → 조건 충족 ${candidates.length}명, 요청 인원 ${safeRequiredPeople || 0}명`
  );

  const topCandidatesForLog = sorted.slice(0, 5).map((candidate) => candidate.name || 'unknown');
  if (topCandidatesForLog.length > 0) {
    console.log(`통역사 추천 상위 후보: ${topCandidatesForLog.join(', ')}`);
  }

  const finalSelectionCount = Math.max(2, safeRequiredPeople);
  const selected = sorted.slice(0, finalSelectionCount);
  const reportCandidates = selected.slice(0, 2);

  reportCandidates.forEach((candidate, index) => {
    const attributeSummary = Object.entries(candidate.attributeScores || {})
      .map(([key, value]) => `${key}:${Number(value).toFixed(2)}`)
      .join(', ');
    console.log(
      `통역사 추천 점수 [${index + 1}위 ${candidate.name || 'unknown'}] score=${candidate.score.toFixed(2)}, raw=${candidate.rawScore.toFixed(2)}, similarity=${candidate.similarityScore.toFixed(2)}(W=${SIMILARITY_BASE_WEIGHT}), attributes={${attributeSummary}}`
    );
  });

  return {
    totalCandidates: interpreterProfiles.length,
    filteredCandidates: candidates.length,
    recommendations: reportCandidates,
    rankedCandidates: selected
  };
}

module.exports = {
  recommendInterpreters
};
