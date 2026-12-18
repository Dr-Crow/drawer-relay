import {test} from "node:test";
import assert from "node:assert/strict";
import {analyze,androidCode,repo,plan} from "../ci/plan.mjs";
import {instructions} from "../ci/release-common.mjs";
import {verify} from "../ci/publish.mjs";
import {execFileSync} from "node:child_process";
import {createHash} from "node:crypto";
import {mkdtempSync,readFileSync,writeFileSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";

test("GitHub-only release tooling excludes the npm publisher and its bundled CLI",()=>{
  const lock=JSON.parse(readFileSync(new URL("../package-lock.json",import.meta.url),"utf8"));
  for (const path of Object.keys(lock.packages))
    assert.doesNotMatch(path,/(^|\/)node_modules\/(@semantic-release\/)?npm$/);
});

const head="b".repeat(40);
for (const [message,expected] of [
  ["fix: correct bar spacing","0.7.1"],["feat(lens): add a shortcut","0.8.0"],
  ["perf: avoid redundant updates","0.7.1"],["feat!: replace stored profiles","1.0.0"],
  ["fix: change route\n\nBREAKING CHANGE: old app IDs are unsupported","1.0.0"],
  ["chore(deps): update release tooling",null],["docs: improve setup",null],["ci: update checks",null],["fix: test [skip release]",null]
]) test(message.split("\n")[0],async()=>{
  const result=await analyze([{message,hash:head}],"0.7.0",head);
  assert.equal(result?.version??null,expected);
  if(expected){
    assert.ok(result.notes.includes(message.split(": ")[1].split("\n")[0]));
    assert.ok(result.code>9);
  }
});
test("multi-commit range, baseline and tags",async()=>{
  const root=mkdtempSync(join(tmpdir(),"relay-plan-"));
  const original=process.cwd();
  try {
    process.chdir(root);
    const git=(...args)=>execFileSync("git",["-c","user.name=Test","-c","user.email=test@example.invalid","-c","commit.gpgSign=false",...args],{stdio:"pipe"});
    git("init","-q","-b","main");
    const commit=m=>git("commit","-q","--allow-empty","-m",m);
    commit("chore: baseline");
    assert.ok((await plan()).skip);
    git("tag","v0.7.0");
    commit("docs: explain installation");
    assert.ok((await plan()).skip);
    commit("fix: correct sizing");
    commit("feat: add keyboard option");
    const result=await plan();
    assert.equal(result.version,"0.8.0");
    assert.equal(result.code,8000);
    assert.match(result.notes,/correct sizing/);
    assert.match(result.notes,/keyboard option/);
    assert.doesNotMatch(result.notes,/explain installation|test@example/);
    git("tag","v0.8.0");
    assert.ok((await plan()).skip);
  } finally { process.chdir(original); rmSync(root,{recursive:true,force:true}); }
});
test("reject code overflow and nonstable versions",()=>{
  for(const v of ["2100.0.0","1.1000.0","0.1.1000","1.0.0-alpha.1"])assert.throws(()=>androidCode(v));
});
test("publisher refuses wrong owner, PR branch, tag, wrong revision, keys and tampering",()=>{
  const p=mkdtempSync(join(tmpdir(),"relay-verify-"));
  const result={version:"0.8.0",head};
  const file="Drawer-Relay-0.8.0.apk";
  const env={CIRCLECI:"true",CIRCLE_JOB:"publish",CIRCLE_BRANCH:"main",
    CIRCLE_PROJECT_USERNAME:"Dr-Crow",CIRCLE_PROJECT_REPONAME:"drawer-relay",
    CIRCLE_WORKFLOW_ID:"3cfb9156-d4ee-4bcd-ab23-2e33e7d72834",
    CIRCLE_SHA1:head,DR_RELEASE_TOKEN:"offline-fixture"};
  const receipt={workflow:env.CIRCLE_WORKFLOW_ID,head,tag:"v0.8.0",
    digest:createHash("sha256").update("fixture").digest("hex")};
  try{
    writeFileSync(join(p,file),"fixture");
    writeFileSync(join(p,"SHA256SUMS"),receipt.digest+"  "+file+"\n");
    assert.equal(verify(env,result,receipt,p),file);
    for (const change of [{CIRCLE_BRANCH:"fork"},{CIRCLE_TAG:"v0.8.0"},{CIRCLE_SHA1:""},
      {CIRCLECI:"false"},{CIRCLE_JOB:"check"},{CIRCLE_PULL_REQUEST:"pr"},
      {CIRCLE_PROJECT_USERNAME:"fork"},{CIRCLE_PROJECT_REPONAME:"other"},
      {DR_RELEASE_TOKEN:""},{GH_TOKEN:"unexpected"},{GITHUB_TOKEN:"extra"},
      {DR_P12_BASE64:"fixture"},{DR_P12_PASSWORD:"fixture"}])
        assert.throws(()=>verify({...env,...change},result,receipt,p));
    for (const change of [{workflow:"other"},{head:"a".repeat(40)},{tag:"v0.7.1"},{digest:"wrong"}])
        assert.throws(()=>verify(env,result,{...receipt,...change},p));
    writeFileSync(join(p,file),"tampered");
    assert.throws(()=>verify(env,result,receipt,p));
  }finally{rmSync(p,{recursive:true,force:true});}
});
test("release links point to the specific tagged APK, checksum and install steps",()=>{
  const text=instructions("0.7.2");
  for(const path of ["releases/download/v0.7.2/Drawer-Relay-0.7.2.apk",
    "releases/download/v0.7.2/SHA256SUMS","blob/v0.7.2/docs/INSTALL.md#moving-from-a-test-build",
    "blob/v0.7.2/RELEASE.md#android-signing"])
    assert.ok(text.includes("https://github.com/"+repo+"/"+path+")"));
});
