import { execFileSync } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import semver from "semver";
import { analyzeCommits } from "@semantic-release/commit-analyzer";
import { generateNotes } from "@semantic-release/release-notes-generator";

export const repo = "Dr-Crow/drawer-relay";
export const url = "https://github.com/" + repo + ".git";
export const preset = { preset: "conventionalcommits" };
export const baseline = "0.7.0";
const git = (...args) => execFileSync("git", args, { encoding: "utf8" }).trim();

export function androidCode(version) {
  if (!/^\d+\.\d+\.\d+$/.test(version) || !semver.valid(version)) throw Error("Invalid version");
  const {major,minor,patch} = semver.parse(version);
  if (minor > 999 || patch > 999 || major > 2099) throw Error("Version out of Android range");
  return major*1000000 + minor*1000 + patch;
}

export async function analyze(commits, previous, head) {
  const context = {
    cwd: process.cwd(), env: {}, logger: {log(){}}, options: {repositoryUrl: url},
    commits: commits.filter(c => !/\[(?:skip release|release skip)\]/i.test(c.message)),
    lastRelease: {version:previous, gitTag:"v"+previous}
  };
  const type = await analyzeCommits(preset, context);
  if (!type) return null;
  const version = semver.inc(previous,type);
  const code = androidCode(version);
  const notes = await generateNotes(preset, {...context,
    nextRelease:{version,gitHead:head,gitTag:"v"+version,type}});
  return {head, previous, version, code, type, notes};
}

export function latestTag() {
  const tags = git("tag","--merged","HEAD","--list","v*").split("\n")
    .filter(t=>/^v\d+\.\d+\.\d+$/.test(t) && semver.valid(t.slice(1)));
  return tags.sort(semver.rcompare)[0];
}

export async function plan() {
  if (git("rev-parse","--is-shallow-repository") !== "false") throw Error("Full history required");
  const head = git("rev-parse","HEAD");
  const tag = latestTag();
  if (!tag) return {skip:"No baseline tag. Release stays off."};
  if (semver.lt(tag,baseline)) throw Error("Unexpected older baseline");
  const hashes = git("rev-list",tag+"..HEAD").split("\n").filter(Boolean);
  const commits = hashes.map(hash=>({hash,message:git("show","-s","--format=%B",hash)}));
  return await analyze(commits,tag.slice(1),head) || {skip:"No release-worthy changes."};
}

// A retried publish can see a tag left behind before the assets were uploaded.
export function checkRetry(result, env) {
  if (!result.skip || (env.CIRCLE_BRANCH!=="main" && env.GITHUB_REF!=="refs/heads/main")) return;
  const tag=latestTag();
  if (tag && git("rev-parse",tag+"^{commit}")===git("rev-parse","HEAD"))
    throw Error("HEAD already has "+tag+". Verify its release and assets with ci/recover_release.py before continuing.");
}

if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  const result=await plan();
  checkRetry(result,process.env);
  mkdirSync("dist/plan",{recursive:true});
  if (result.skip) {
    writeFileSync("dist/plan/skip",result.skip+"\n");
    console.log(result.skip);
  } else {
    const {notes,...info}=result;
    writeFileSync("dist/plan/version.json",JSON.stringify(info,null,2)+"\n");
    writeFileSync("dist/plan/notes.md",notes);
    console.log("Proposed v"+info.version+" (Android "+info.code+")");
  }
}
