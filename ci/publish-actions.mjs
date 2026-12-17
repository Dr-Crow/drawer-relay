// The fallback uses GitHub's ephemeral token and the read-only verification job's outputs.
import {pathToFileURL} from "node:url";
import {plan,repo} from "./plan.mjs";
import {checkFiles,publish,publisher} from "./release-common.mjs";

export function verifyActions(env,result,folder="dist/release") {
  if (env.GITHUB_ACTIONS!=="true" || env.GITHUB_EVENT_NAME!=="push" ||
      env.GITHUB_REF!=="refs/heads/main" || env.GITHUB_REPOSITORY!==repo ||
      env.GITHUB_SHA!==result.head || !/^[0-9a-f]{40}$/.test(result.head) ||
      env.VERIFIED_TAG!=="v"+result.version || !env.GITHUB_TOKEN ||
      env.GH_TOKEN || env.DR_RELEASE_TOKEN || env.DR_P12_BASE64 || env.DR_P12_PASSWORD)
    throw Error("Unexpected Actions destination, revision, version or credential");
  return checkFiles(result,env.VERIFIED_DIGEST,folder);
}

export async function run() {
  if (publisher()!=="actions") throw Error("Actions publication disabled");
  const result=await plan();
  if (result.skip) throw Error("Recheck the existing tag and release before retrying");
  const file=verifyActions(process.env,result);
  const token=process.env.GITHUB_TOKEN;
  delete process.env.GITHUB_TOKEN;
  await publish(result,file,token);
}
if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) await run();
