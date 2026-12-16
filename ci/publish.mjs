// Only the publish job receives GitHub write access. It never gets an Android signing key.
import { execFileSync } from "node:child_process";
import { readFileSync, readdirSync } from "node:fs";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";
import { plan, preset, repo, url } from "./plan.mjs";

export function verify(env, result, folder="dist/release") {
  if (env.GITHUB_ACTIONS!=="true" || env.GITHUB_EVENT_NAME!=="push" ||
      env.GITHUB_REF!=="refs/heads/main" || env.GITHUB_REPOSITORY!==repo ||
      env.GITHUB_SHA!==result.head || !/^[0-9a-f]{40}$/.test(result.head) ||
      env.VERIFIED_TAG!=="v"+result.version || !env.GITHUB_TOKEN || env.GH_TOKEN ||
      env.DR_P12_BASE64 || env.DR_P12_PASSWORD)
    throw Error("Wrong destination, branch, revision, version or credential");
  const file="Drawer-Relay-"+result.version+".apk";
  if (readdirSync(folder).sort().join("|")!==[file,"SHA256SUMS"].sort().join("|"))
    throw Error("Unexpected artifacts");
  const hash=createHash("sha256").update(readFileSync(folder+"/"+file)).digest("hex");
  if (hash!==env.VERIFIED_DIGEST || readFileSync(folder+"/SHA256SUMS","utf8")!==hash+"  "+file+"\n")
    throw Error("Checksum mismatch");
  return file;
}

export async function run() {
  const result=await plan();
  if (result.skip) throw Error("A release was staged but no longer applies");
  const file=verify(process.env,result);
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
      ["@semantic-release/github",{
        assets:["dist/release/"+file,"dist/release/SHA256SUMS"],
        successComment:false,failComment:false,releasedLabels:false,labels:false
      }]
    ]
  });
  if (!report) throw Error("No release was created");
}
if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) await run();
