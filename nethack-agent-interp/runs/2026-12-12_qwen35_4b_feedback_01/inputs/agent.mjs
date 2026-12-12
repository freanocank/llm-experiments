// One fresh DeepSeek Harness Agent, up to two proposals. Local stdio is its only model route.
import { createRequire } from 'node:module'
import { createInterface } from 'node:readline'
import { realpathSync } from 'node:fs'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'
const req = createRequire(realpathSync(process.argv[2]))
const pkg = name => import(pathToFileURL(req.resolve('@deepseek-ai/' + name)).href)
const { Context } = await pkg('cordis')
const { LlmAdapter } = await pkg('dsh-llm')
const { defineTool } = await pkg('dsh-tools')
const input = createInterface({input:process.stdin})[Symbol.asyncIterator]()
const read = async () => JSON.parse((await input.next()).value)
const emit = value => process.stdout.write(JSON.stringify(value)+'\n')
const {model, prompt, tool, feedback} = await read()
const ctx = new Context()
const mounted = [
  ['session-projection'],['llm'],['session'],
  ['system-prompt',{includeHarnessIdentity:false,includeRuntimeContext:false,
      personaPrefix:'你是一个游戏助手。请按用户要求选择下一步。',personaSuffix:''}],
  ['tools',{mode:'native'}],['agent'],['agent-loop',{agents:[]}]
]
for(const [name, config] of mounted)
  await ctx.plugin((await pkg('dsh-'+name)).default, config ?? {})
let requested = 0
const actions = []
class Local extends LlmAdapter {
  async *stream({provider,model:id,messages,tools,system}) {
    // A single retry after a blocked direction.
    if(++requested > 2) throw new Error('End of two-decision observation.')
    assert.equal(provider, 'local')
    assert.equal(id, model)
    emit({type:'request',messages,tools:tools??[],system})
    const reply = await read()
    const isCall = reply.name !== undefined
    const block = isCall ? {type:'tool-call',id:'call'+requested,name:reply.name,arguments:JSON.stringify(reply.args)}
                         : {type:'text',text:reply.text}
    yield {type:'block-start',index:0,blockType:block.type}
    if(isCall) yield {type:'tool-call-delta',index:0,id:block.id,name:block.name,argumentsDelta:block.arguments}
    else yield {type:'text-delta',index:0,text:block.text}
    yield {type:'block-end',index:0,block}
    yield {type:'finish',reason:{kind:isCall?'tool-calls':'stop'}}
  }
}
ctx.llm.registerAdapter(['local'],new Local())
if(tool) {
  ctx.tools.register(defineTool({
    name:tool.name, description:tool.description,
    parameters:{direction:{type:'string',required:true,enum:tool.parameters.properties.direction.enum}},
    output:{schema:{type:'string'},render:(_,v)=>[{type:'text',text:v}]},
    async execute({direction},exec) {
      actions.push(direction)
      const grid = prompt.split('\n').slice(-7)
      const y = grid.findIndex(r=>r.includes('@'))
      const x = grid[y].indexOf('@')
      const [dy,dx] = {north:[-1,0],south:[1,0],east:[0,1],west:[0,-1]}[direction]
      const cell = grid[y + dy][x + dx]
      assert.ok(['X','.'].includes(cell))
      if(cell === 'X' && actions.length===1) return feedback
      exec.concludeTurn()
      return cell === '.' ? '通过。' : '拦截。' 
    }
  }))
}
const handle = await ctx.agents.create({sessionId:'pilot',agentOptions:{provider:'local',model}})
handle.agent.followup({role:'user',content:[{type:'text',text:prompt}],source:{kind:'user'}})
await handle.agent.whenIdle()
emit({type:'result',requested,actions})
await handle.dispose()
await ctx.fiber.dispose()
process.stdin.destroy()
