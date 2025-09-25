const fs = require('fs');
const path = require('path');

const INTERPRETER_DATA_PATH = path.join(__dirname, 'deployment/backend/api/data/interpreters.json');

const raw = fs.readFileSync(INTERPRETER_DATA_PATH, 'utf-8');
const data = JSON.parse(raw);
const mapped = data.map((interpreter) => ({
  talentId: interpreter.talentId,
  name: interpreter.name,
  workExperienceYears: interpreter.workExperienceYears || 0,
  industrySummary: interpreter.industryClientSummary || [],
  flags: interpreter.flags || {},
}));
console.log(mapped.slice(0, 3));
