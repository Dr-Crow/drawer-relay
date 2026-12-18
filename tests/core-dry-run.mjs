import {release} from '../ci/release-common.mjs';
import {execFileSync} from 'node:child_process'
import {mkdtempSync, rmSync} from 'node:fs';
import {pathToFileURL} from 'node:url'
import {join} from 'node:path';
import {tmpdir} from 'node:os'
import assert from 'node:assert/strict';
import {preset, plan} from '../ci/plan.mjs'
// Limit all Git operations in this rehearsal to a temporary local file mirror.
process.env.GIT_CONFIG_NOSYSTEM='1'
process.env.GIT_ALLOW_PROTOCOL='file'
for(const name of Object.keys(process.env)){
 if(!['PATH','LANG','GIT_CONFIG_NOSYSTEM','GIT_ALLOW_PROTOCOL','HOME','TMPDIR'].includes(name)) delete process.env[name]
}
const temp=mkdtempSync(join(tmpdir(),'release-'))
process.env.HOME=temp
const cwd=process.cwd()
const git=(...args)=>execFileSync('git',['-c','user.name=Test','-c','user.email=test@example.invalid','-c','commit.gpgSign=false',...args],{encoding:'utf8'}).trim()
try{
 process.chdir(temp)
 git('init','-q','-b','main')
 git('commit','--allow-empty','-qm','chore: baseline')
 git('tag','v0.7.0')
 git('commit','--allow-empty','-qm','feat: add shortcut')
 const predicted=await plan()
 const remote=join(temp,'owner','release.git')
 git('clone','--quiet','--bare','.',remote)
 git('remote','add','origin',remote)
 const report=await release({dryRun:true,repositoryUrl:pathToFileURL(remote).href,branches:['main'],plugins:[
 ['@semantic-release/commit-analyzer',preset],
 {verifyRelease:(_,ctx)=>{assert.equal(ctx.nextRelease.version,predicted.version);assert.equal(ctx.nextRelease.gitHead,predicted.head)}},
 ['@semantic-release/release-notes-generator',preset]
 ]},{cwd:temp,env:process.env})
 assert.ok(report)
 assert.equal(report.nextRelease.version,'0.8.0')
 assert.equal(git('tag','--list'),'v0.7.0')
 assert.match(report.nextRelease.notes,/add shortcut/)
 console.log('PASS semantic-release core dry run against an isolated file-only Git mirror')
} finally {process.chdir(cwd); rmSync(temp,{recursive:true,force:true})}
