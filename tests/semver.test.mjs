import {test} from "node:test";
import assert from "node:assert/strict";
import {analyze,androidCode,repo,plan} from "../ci/plan.mjs";
import {verify} from "../ci/publish.mjs";
import {execFileSync} from "node:child_process";
import {createHash} from "node:crypto";
import {mkdtempSync,writeFileSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";

const head="b".repeat(40);
for (const [message,expected] of [
  ["fix: correct bar spacing","0.7.1"],["feat(lens): add a shortcut","0.8.0"],
  ["perf: avoid redundant updates","0.7.1"],["feat!: replace stored profiles","1.0.0"],
  ["fix: change route\n\nBREAKING CHANGE: old app IDs are unsupported","1.0.0"],
  ["docs: improve setup",null],["ci: update checks",null],["fix: test [skip release]",null]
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
  const env={GITHUB_ACTIONS:"true",GITHUB_EVENT_NAME:"push",GITHUB_REF:"refs/heads/main",
    GITHUB_SHA:head,GITHUB_REPOSITORY:repo,GITHUB_TOKEN:"offline-fixture",VERIFIED_TAG:"v0.8.0",
    VERIFIED_DIGEST:createHash("sha256").update("fixture").digest("hex")};
  try{
    writeFileSync(join(p,file),"fixture");
    writeFileSync(join(p,"SHA256SUMS"),createHash("sha256").update("fixture").digest("hex")+"  "+file+"\n");
    assert.equal(verify(env,result,p),file);
    for (const change of [{GITHUB_REF:"refs/heads/fork"},{GITHUB_REF:"refs/tags/v0.8.0"},
      {GITHUB_SHA:""},{GITHUB_ACTIONS:"false"},{GITHUB_EVENT_NAME:"pull_request"},
      {GITHUB_REPOSITORY:"other/repo"},{GITHUB_TOKEN:""},{GH_TOKEN:"unexpected"},
      {VERIFIED_TAG:"v0.7.1"},{VERIFIED_DIGEST:"wrong"},{DR_P12_BASE64:"fixture"},{DR_P12_PASSWORD:"fixture"}])
        assert.throws(()=>verify({...env,...change},result,p));
    writeFileSync(join(p,file),"tampered");
    assert.throws(()=>verify(env,result,p));
  }finally{rmSync(p,{recursive:true,force:true});}
});
