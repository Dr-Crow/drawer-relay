// Only this main-only CircleCI job receives the repository-scoped publishing credential.
import { execFileSync } from "node:child_process";
import { readFileSync, readdirSync, lstatSync } from "node:fs";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";
import { plan, preset, repo, url } from "./plan.mjs";

export function verify(env, result, receipt, folder="dist/release") {
  if (env.CIRCLECI!=="true" || env.CIRCLE_BRANCH!=="main" || env.CIRCLE_TAG ||
      env.CIRCLE_PULL_REQUEST || env.CIRCLE_JOB!=="publish" ||
      env.CIRCLE_PROJECT_USERNAME+"/"+env.CIRCLE_PROJECT_REPONAME!==repo ||
      env.CIRCLE_SHA1!==result.head || !/^[0-9a-f]{40}$/.test(result.head) ||
      !/^[0-9a-f-]{36}$/.test(env.CIRCLE_WORKFLOW_ID) ||
      receipt.workflow!==env.CIRCLE_WORKFLOW_ID || receipt.head!==result.head ||
      receipt.tag!=="v"+result.version || !env.DR_RELEASE_TOKEN ||
      env.GITHUB_TOKEN || env.GH_TOKEN || env.DR_P12_BASE64 || env.DR_P12_PASSWORD)
    throw Error("Wrong destination, branch, revision, workflow, version or credential");
  const file="Drawer-Relay-"+result.version+".apk";
  if (!lstatSync(folder).isDirectory() ||
      readdirSync(folder).sort().join("|")!==[file,"SHA256SUMS"].sort().join("|") ||
      ![file,"SHA256SUMS"].every(name=>lstatSync(folder+"/"+name).isFile()))
    throw Error("Unexpected artifacts");
  const hash=createHash("sha256").update(readFileSync(folder+"/"+file)).digest("hex");
  if (hash!==receipt.digest || readFileSync(folder+"/SHA256SUMS","utf8")!==hash+"  "+file+"\n")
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

export async function run() {
  const result=await plan();
  if (result.skip) throw Error("A release was staged but no longer applies");
  const receipt=JSON.parse(readFileSync("dist/verified.json","utf8"));
  const file=verify(process.env,result,receipt);
  const token=process.env.DR_RELEASE_TOKEN;
  delete process.env.DR_RELEASE_TOKEN;
  const tip=execFileSync("git",["ls-remote",url,"refs/heads/main"],{encoding:"utf8"}).split(/\s/)[0];
  if (tip!==result.head) throw Error("Stale pipeline");
  const {default:release}=await import("semantic-release");
  const report=await release({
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
  },{env:{...process.env,GITHUB_TOKEN:token}});
  if (!report) throw Error("No release was created");
}
if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) await run();
