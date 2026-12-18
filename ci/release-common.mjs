import {execFileSync} from "node:child_process";
import {readFileSync, readdirSync, lstatSync} from "node:fs";
import {createHash} from "node:crypto";
import {preset, repo, url} from "./plan.mjs";

export function checkFiles(result,digest,folder) {
  const file="Drawer-Relay-"+result.version+".apk";
  if (!lstatSync(folder).isDirectory() ||
      readdirSync(folder).sort().join("|")!==[file,"SHA256SUMS"].sort().join("|") ||
      ![file,"SHA256SUMS"].every(name=>lstatSync(folder+"/"+name).isFile()))
    throw Error("Unexpected artifacts");
  const hash=createHash("sha256").update(readFileSync(folder+"/"+file)).digest("hex");
  if (hash!==digest || readFileSync(folder+"/SHA256SUMS","utf8")!==hash+"  "+file+"\n")
    throw Error("Checksum mismatch");
  return file;
}

export function instructions(version) {
  const base="https://github.com/"+repo;
  return [
    "### Install Drawer Relay",
    "",
    "Download [Drawer-Relay-"+version+".apk]("+base+"/releases/download/v"+version+"/Drawer-Relay-"+version+".apk) for Android 12 or newer.",
    "Check [SHA256SUMS]("+base+"/releases/download/v"+version+"/SHA256SUMS) and the [production signer]("+base+"/blob/v"+version+"/RELEASE.md#android-signing).",
    "Coming from a test build? [Read the migration steps]("+base+"/blob/v"+version+"/docs/INSTALL.md#moving-from-a-test-build) before uninstalling."
  ].join("\n");
}

export function releaseOptions(result,file) {
  return {
    repositoryUrl:url, branches:["main"], tagFormat:"v${version}",
    plugins:[
      ["@semantic-release/commit-analyzer",preset],
      {verifyRelease:(_,ctx)=>{
        if (ctx.nextRelease.version!==result.version || ctx.nextRelease.gitHead!==result.head)
          throw Error("Staged APK disagrees with the proposed release");
      }},
      ["@semantic-release/release-notes-generator",preset],
      {generateNotes:()=>instructions(result.version)},
      ["@semantic-release/github",{
        assets:["dist/release/"+file,"dist/release/SHA256SUMS"],
        successComment:false,failComment:false,releasedLabels:false,labels:false
      }]
    ]
  };
}

// The standalone engine has no CLI safety defaults. Require a main push
// for real runs, in addition to the artifact and workflow checks in publish.mjs.
export async function release(options, {env, cwd=process.cwd(), stdout=process.stdout, stderr=process.stderr}) {
  const {default:run, getLogger, resolveConfig, resolveEnvCi}=await import("@semantic-release/core");
  const envCi=resolveEnvCi({env,cwd});
  if (options.dryRun!==true && (!envCi.isCi || envCi.service!=="circleci" ||
      envCi.isPr || envCi.tag || envCi.branch!=="main" || env.CIRCLE_JOB!=="publish"))
    throw Error("Release requires a CircleCI main publish job");
  const context={cwd,env,envCi,stdout,stderr};
  context.logger=getLogger(context);
  const resolved=await resolveConfig(context,options,{buildPlugins:true});
  return run({context:{...context,options:resolved.options},plugins:resolved.plugins});
}

export async function publish(result,file,token) {
  const tip=execFileSync("git",["ls-remote",url,"refs/heads/main"],{encoding:"utf8"}).split(/\s/)[0];
  if (tip!==result.head) throw Error("Stale pipeline");
  const report=await release(releaseOptions(result,file),{env:{...process.env,GITHUB_TOKEN:token}});
  if (!report || report.nextRelease.gitTag!=="v"+result.version ||
      report.nextRelease.gitHead!==result.head) throw Error("Release was skipped or changed");
}
