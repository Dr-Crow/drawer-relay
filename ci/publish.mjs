// The restricted CircleCI publisher requires the receipt from this exact workflow.
import {readFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
import {plan,repo} from "./plan.mjs";
import {checkFiles,publish,publisher} from "./release-common.mjs";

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
  return checkFiles(result,receipt.digest,folder);
}

export async function run() {
  if (publisher()!=="circleci") throw Error("CircleCI publication disabled");
  const result=await plan();
  if (result.skip) throw Error("A release was staged but no longer applies");
  const receipt=JSON.parse(readFileSync("dist/verified.json","utf8"));
  const file=verify(process.env,result,receipt);
  const token=process.env.DR_RELEASE_TOKEN;
  delete process.env.DR_RELEASE_TOKEN;
  await publish(result,file,token);
}
if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) await run();
