// No remote API calls. Real semantic-release and Git against isolated file-only mirrors.
import assert from "node:assert/strict";
import {execFileSync} from "node:child_process";
import {createHash} from "node:crypto";
import {mkdirSync,mkdtempSync,rmSync,writeFileSync} from "node:fs";
import {join} from "node:path";
import {tmpdir} from "node:os";
import {pathToFileURL} from "node:url";
import release from "semantic-release";
import {checkRetry,plan,repo} from "../ci/plan.mjs";
import {verify,run as circle} from "../ci/publish.mjs";
import {verifyActions,run as actions} from "../ci/publish-actions.mjs";
import {publisher,releaseOptions} from "../ci/release-common.mjs";

const root=mkdtempSync(join(tmpdir(),"relay-publish-"));
const initial=process.cwd();
for(const key of Object.keys(process.env))
  if (!["PATH","LANG","TMPDIR"].includes(key)) delete process.env[key];
Object.assign(process.env,{HOME:root,GIT_CONFIG_NOSYSTEM:"1",GIT_ALLOW_PROTOCOL:"file",
  GIT_AUTHOR_NAME:"Test",GIT_COMMITTER_NAME:"Test",GIT_AUTHOR_EMAIL:"test@example.invalid",
  GIT_COMMITTER_EMAIL:"test@example.invalid"});
const git=(...args)=>execFileSync("git",args,{encoding:"utf8"}).trim();

async function exercise(mode,interrupt) {
  const work=join(root,mode+(interrupt?"-failure":"-success"));
  mkdirSync(work);
  process.chdir(work);
  git("init","-q","-b","main");
  mkdirSync("ci");
  writeFileSync("ci/publisher","bad");
  assert.throws(()=>publisher(),/Unknown/);
  writeFileSync("ci/publisher",mode+"\n");
  assert.equal(publisher(),mode);
  await assert.rejects(mode==="actions"?circle():actions(), /publication disabled/);
  git("add","ci/publisher");
  git("commit","-qm","chore: baseline");
  git("tag","v0.7.1");
  git("commit","--allow-empty","-qm","fix: verify both release assets");
  const result=await plan();
  assert.equal(result.version,"0.7.2");
  const file="Drawer-Relay-0.7.2.apk";
  const digest=createHash("sha256").update("fixture").digest("hex");
  const workflow="12345678-abcd-4567-8123-456789012345";
  const receipt={workflow,tag:"v0.7.2",digest,head:result.head};
  const github={GITHUB_ACTIONS:"true",GITHUB_TOKEN:"offline",GITHUB_EVENT_NAME:"push",
    GITHUB_REPOSITORY:repo,GITHUB_REF:"refs/heads/main",GITHUB_SHA:result.head,
    VERIFIED_TAG:receipt.tag,VERIFIED_DIGEST:digest};
  const ci={CIRCLECI:"true",CIRCLE_JOB:"publish",CIRCLE_BRANCH:"main",CIRCLE_SHA1:result.head,
    CIRCLE_PROJECT_USERNAME:"Dr-Crow",CIRCLE_PROJECT_REPONAME:"drawer-relay",
    CIRCLE_WORKFLOW_ID:workflow,DR_RELEASE_TOKEN:"offline"};
  mkdirSync("dist/release",{recursive:true});
  writeFileSync("dist/release/"+file,"fixture");
  writeFileSync("dist/release/SHA256SUMS",digest+"  "+file+"\n");
  for (const change of [{GITHUB_TOKEN:""},{DR_RELEASE_TOKEN:"wrong"},{GITHUB_EVENT_NAME:"pull_request"},
    {GITHUB_REPOSITORY:"fork/other"},{GITHUB_REF:"refs/heads/other"},{GITHUB_SHA:"wrong"},
    {VERIFIED_TAG:"v0.7.1"},{VERIFIED_DIGEST:"wrong"},{GH_TOKEN:"wrong"},{DR_P12_BASE64:"wrong"}])
    assert.throws(()=>verifyActions({...github,...change},result));
  assert.throws(()=>verifyActions(ci,result));
  assert.throws(()=>verify(github,result,receipt));
  const checked=mode==="actions"?verifyActions(github,result):verify(ci,result,receipt);
  assert.equal(checked,file);
  const remote=join(root,"mirrors",mode+(interrupt?"-failure":"-success")+".git");
  git("clone","-q","--bare",".",remote);
  git("remote","add","origin",remote);
  const options=releaseOptions(result,checked);
  const [plugin,config]=options.plugins.pop();
  assert.equal(plugin,"@semantic-release/github");
  assert.deepEqual(config.assets,["dist/release/"+file,"dist/release/SHA256SUMS"]);
  const tagRef="refs/tags/"+receipt.tag;
  const remoteTag=()=>git("--git-dir",remote,"rev-parse",tagRef);
  let invoked=false;
  options.plugins.push({publish:(_,ctx)=>{
    assert.equal(remoteTag(),result.head);
    assert.equal(ctx.nextRelease.gitHead,result.head);
    assert.match(ctx.nextRelease.notes,/verify both release assets/);
    assert.ok(ctx.nextRelease.notes.includes("/releases/download/v0.7.2/"+file));
    invoked=true;
    if (interrupt) throw Error("Simulated disconnect after tag");
    return {name:"local fixture"};
  }});
  const quiet={write(){return true;}};
  const execute=()=>release({...options,ci:false,dryRun:false,repositoryUrl:pathToFileURL(remote).href},
    {cwd:work,env:process.env,stdout:quiet,stderr:quiet});
  if (interrupt) await assert.rejects(execute(),/Simulated disconnect after tag/);
  else assert.equal((await execute()).nextRelease.gitTag,receipt.tag);
  assert.ok(invoked);
  const retry=await plan();
  assert.ok(retry.skip,"a tagged rerun cannot recreate missing assets");
  for (const env of [github,ci]) assert.throws(()=>checkRetry(retry,env),/already has/);
  git("commit","--allow-empty","-qm","docs: no release needed");
  for (const env of [github,ci]) checkRetry(await plan(),env);
  assert.equal(remoteTag(),result.head);
  console.log("PASS",mode,interrupt?"tag survived injected failure":"local publisher");
}

try {
  for(const mode of ["actions","circleci"]) for(const interrupt of [false,true])
    await exercise(mode,interrupt);
} finally {
  process.chdir(initial);
  rmSync(root,{recursive:true,force:true});
}
