// No remote API calls. Real semantic-release and Git against isolated file-only mirrors.
import assert from "node:assert/strict";
import {execFileSync} from "node:child_process";
import {createHash} from "node:crypto";
import {mkdirSync,mkdtempSync,rmSync,writeFileSync} from "node:fs";
import {join} from "node:path";
import {tmpdir} from "node:os";
import {pathToFileURL} from "node:url";
import {checkRetry,plan} from "../ci/plan.mjs";
import {verify} from "../ci/publish.mjs";
import {release,releaseOptions} from "../ci/release-common.mjs";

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
  git("commit","--allow-empty","-qm","chore: baseline");
  git("tag","v0.7.1");
  git("commit","--allow-empty","-qm","fix: verify both release assets");
  const result=await plan();
  assert.equal(result.version,"0.7.2");
  const file="Drawer-Relay-0.7.2.apk";
  const digest=createHash("sha256").update("fixture").digest("hex");
  const workflow="12345678-abcd-4567-8123-456789012345";
  const receipt={workflow,tag:"v0.7.2",digest,head:result.head};
  const ci={CIRCLECI:"true",CIRCLE_JOB:"publish",CIRCLE_BRANCH:"main",CIRCLE_SHA1:result.head,
    CIRCLE_PROJECT_USERNAME:"Dr-Crow",CIRCLE_PROJECT_REPONAME:"drawer-relay",
    CIRCLE_WORKFLOW_ID:workflow,DR_RELEASE_TOKEN:"offline"};
  mkdirSync("dist/release",{recursive:true});
  writeFileSync("dist/release/"+file,"fixture");
  writeFileSync("dist/release/SHA256SUMS",digest+"  "+file+"\n");
  const checked=verify(ci,result,receipt);
  assert.equal(checked,file);
  const remote=join(root,"mirrors",mode+(interrupt?"-failure":"-success")+".git");
  git("clone","-q","--bare",".",remote);
  git("remote","add","origin",remote);
  const options=releaseOptions(result,checked);
  const [plugin,config]=options.plugins.pop();
  assert.equal(plugin,"@semantic-release/github");
  // Load the real plugin locally. Only the fixture below may execute its publish step.
  const github=await import(plugin);
  for (const hook of ["verifyConditions","publish","success","fail"])
    assert.equal(typeof github[hook],"function");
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
  const execute=env=>release({...options,repositoryUrl:pathToFileURL(remote).href},
    {cwd:work,env:{...process.env,...env},stdout:quiet,stderr:quiet});
  for (const change of [{CIRCLECI:""},{CIRCLE_PR_NUMBER:"1"},{CIRCLE_TAG:"v0.7.2"},
                        {CIRCLE_BRANCH:"side"},{CIRCLE_JOB:"check"}])
    await assert.rejects(execute({...ci,...change}),/requires a CircleCI main publish job/);
  assert.equal(git("tag","--list"),"v0.7.1");
  assert.equal(invoked,false);
  if (interrupt) await assert.rejects(execute(ci),/Simulated disconnect after tag/);
  else assert.equal((await execute(ci)).nextRelease.gitTag,receipt.tag);
  assert.ok(invoked);
  const retry=await plan();
  assert.ok(retry.skip,"a tagged rerun cannot recreate missing assets");
  assert.throws(()=>checkRetry(retry,ci),/already has/);
  git("commit","--allow-empty","-qm","docs: no release needed");
  checkRetry(await plan(),ci);
  assert.equal(remoteTag(),result.head);
  console.log("PASS",mode,interrupt?"tag survived injected failure":"local publisher");
}

try {
  for(const interrupt of [false,true]) await exercise("circleci",interrupt);
} finally {
  process.chdir(initial);
  rmSync(root,{recursive:true,force:true});
}
