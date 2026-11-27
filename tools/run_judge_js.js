// run_judge_js.js —— 一致性测试运行器：stdin 读场景，stdout 出判定结果
// 用法：node tools/run_judge_js.js < scenarios.json > results.json
const fs = require("fs");
const path = require("path");
const { judge } = require(path.join(__dirname, "..", "docs", "judge.js"));
const data = require(path.join(__dirname, "..", "docs", "data.js"));

const scenarios = JSON.parse(fs.readFileSync(0, "utf-8")); // [{case_id, answers}]
const out = scenarios.map(s => {
  const caseObj = data.cases.find(c => c.id === s.case_id);
  return judge(caseObj, s.answers);
});
process.stdout.write(JSON.stringify(out));
