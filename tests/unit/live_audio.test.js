const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const app = fs.readFileSync(process.argv[2], "utf8");
function block(start, end) {
  const from = app.indexOf(start);
  const to = app.indexOf(end, from + start.length);
  assert(from >= 0 && to > from, `Missing block: ${start}`);
  return app.slice(from, to);
}
const script = [
  block("const GD_TTL=", "const esc="),
  block("let AC=null,audioErr=", '/* split "title'),
  block("const backgroundAudio=", "/* ---------- season context:"),
  block("const GAME_DAY_TD_STAT=", "function gameDayLocalTarget(")
].join("\n");

function fixture() {
  const starts = [], stops = [], fetched = [];
  let refreshes = 0, now = 1_200_000, resumeCount = 0, canResume = false, interval;
  const settings = {value:"3",textContent:"",classList:{toggle(){}},setAttribute(){}};
  class Audio {
    constructor() { this.state="running";this.currentTime=10;this.destination={}; }
    addEventListener() {}
    resume() {
      resumeCount++;
      if(canResume)this.state="running";
      return Promise.resolve();
    }
    createOscillator() {
      return {
        frequency:{},connect(){},disconnect(){},addEventListener(){},
        start(time){starts.push(time)},stop(time){stops.push(time)}
      };
    }
    createGain() {
      return {gain:{setValueAtTime(){},linearRampToValueAtTime(){},exponentialRampToValueAtTime(){}},connect(){},disconnect(){}};
    }
  }
  const league={sc:{rush_td:6},id:"lg",league:{name:"Fixture"}};
  const match={lg:league,mine:new Set(["p1"]),opp:new Set(),A:{matchup_id:1},a:{total:6},b:{total:0},live:true,final:false};
  const play={key:"event:one",seq:10,td:true,yd:12,per:2,clk:"10:00",players:[{id:"p1",role:"run"}]};
  const context={
    S:{sound:true,okGames:true,week:16,nflWeek:16,tab:"m",updated:0,games:{KC:{eid:"event",state:"in"}},drv:{event:{}}},
    document:{hidden:false},window:{AudioContext:Audio,innerWidth:390},
    Date:{now:()=>now},$:()=>settings,addEventListener(){},quiet:()=>false,
    setInterval(fn){interval=fn},clearInterval(){},setTimeout(){return 1},clearTimeout(){},
    refreshDue:()=>true,refresh:()=>refreshes++,save(){},saveGameDay(){},
    gameDayScope:()=>true,gameDayCanCatchUp:()=>false,gameDayMatchups:()=>[match],
    gameDayImpact:(_m,me,op)=>({me,op}),pinfo:()=>({team:"KC",name:"Fixture Player"}),
    rpParse:()=>[play],rpCore:id=>fetched.push(id),rpPts:()=>6,rpStats:()=>({rush_td:1}),
    calcPts:()=>6,clockSec:()=>600,f2:n=>n.toFixed(2),r2:n=>n,vis:()=>[],render(){},renderGameDayAlert(){}
  };
  vm.createContext(context);
  vm.runInContext(script,context);
  now+=245_000;
  play.t=now-2000;
  const run=code=>vm.runInContext(code,context);
  return {
    context,run,starts,stops,fetched,play,match,
    at:age=>{now+=age},allowResume:()=>{canResume=true},
    refreshes:()=>refreshes,resumeCount:()=>resumeCount,tick:()=>interval(),
    unlock:()=>run("unlock(true)"),sync:()=>run("syncGameDay(Date.now())")
  };
}

async function main() {
  {
    const f=fixture();
    await f.unlock();
    f.context.document.hidden=true;
    f.sync();
    assert(f.starts.length>0,"A hidden browser tab should sound an eligible touchdown");
    const initial=f.starts.length;
    assert.equal(f.run("GD.queue.length"),0,"Hidden alerts do not queue a visual popup");
    f.context.document.hidden=false;
    f.sync();
    assert.equal(f.starts.length,initial,"Returning to the tab doesn't repeat the sound");
  }
  {
    const f=fixture();
    await f.unlock();
    f.run('AC.state="interrupted";schedule()');
    f.context.document.hidden=true;
    f.tick();
    assert.equal(f.refreshes(),1,"An interrupted audio context on a narrow screen still polls");
    f.tick();
    assert.equal(f.refreshes(),1,"Background polling is rate-limited");
    f.at(20000);
    f.tick();
    assert.equal(f.refreshes(),2);
    f.run("soundSwitch(false)");
    f.at(20000);
    f.tick();
    assert.equal(f.refreshes(),2,"Muting stops background polling");
  }
  {
    const f=fixture();
    await f.unlock();
    f.context.S.tab="s";
    f.sync();
    assert(f.starts.length>0,"Other Wingman tabs sound eligible touchdowns");
    const initial=f.starts.length;
    f.run('S.tab="m";advanceGameDayAlert(Date.now())');
    assert.equal(f.starts.length,initial,"Popping a visual doesn't repeat its sound");
  }
  {
    const f=fixture();
    await f.unlock();
    f.run('S.tab="g";GD.pin="other";GD.audio="pin";S.games.DAL={eid:"other",state:"in"}');
    f.sync();
    assert.equal(f.starts.length,0,"Pinned-game mode filters unrelated NFL sounds");
    assert(f.run("GD.active"),"The visual remains available for a filtered sound");
  }
  {
    const f=fixture();
    await f.unlock();
    f.at(180000);
    f.sync();
    assert(f.starts.length>0,"A delayed play older than the visual window still sounds");
    assert.equal(f.run("GD.queue.length"),0);
  }
  {
    const f=fixture();
    await f.unlock();
    f.at(305000);
    f.sync();
    assert.equal(f.starts.length,0,"Stale plays after a long gap do not sound");
  }
  {
    const f=fixture();
    await f.unlock();
    const participants=f.play.players;
    f.play.players=[];
    f.sync();
    assert.equal(f.starts.length,0);
    assert.deepEqual(f.fetched,["event"],"Ask the play feed for missing scoring attribution");
    f.play.players=participants;
    f.sync();
    const initial=f.starts.length;
    assert(initial>0,"Sound the same play once the scorer is known");
    f.sync();
    assert.equal(f.starts.length,initial,"Repeat feed records do not replay sound");
  }
  {
    const f=fixture();
    await f.unlock();
    f.play.td=false;
    f.sync();
    assert.equal(f.starts.length,0,"Ordinary short plays remain quiet");
    f.play.td=true;
    f.sync();
    assert(f.starts.length>0,"A later touchdown revision is still eligible");
  }
  {
    const f=fixture();
    await f.unlock();
    f.context.document.hidden=true;
    f.sync();
    f.context.rpParse=()=>[];
    f.match.live=false;
    f.match.final=true;
    f.context.gameDayCanCatchUp=()=>true;
    const initial=f.starts.length;
    f.sync();
    assert(f.starts.length>initial,"A new final sounds while the browser tab is hidden");
  }
  {
    const f=fixture();
    await f.unlock();
    f.run('AC.state="interrupted"');
    f.sync();
    assert.equal(f.starts.length,0);
    assert.equal(f.resumeCount(),1,"Try to resume interrupted audio");
    f.allowResume();
    await f.unlock();
    assert(f.starts.length>0,"Play the queued cue after audio recovers");
    const previous=f.stops.length;
    f.run("soundSwitch(false)");
    assert(f.stops.length>previous,"Muting cancels scheduled audio");
  }
  {
    const f=fixture();
    await f.unlock();
    f.run('AC.state="interrupted"');
    f.sync();
    f.at(61000);
    f.allowResume();
    await f.unlock();
    assert.equal(f.starts.length,0,"Expired recovery cues stay silent");
    f.run('AC.state="closed";alertSound("td")');
    await Promise.resolve();
    assert(f.starts.length>0,"Recreate a closed context on the next cue");
  }
  console.log("PASS live audio: background and app tabs, pin scope, delayed plays, retries, finals, recovery, mute and dedupe");
}
main().catch(error=>{console.error(error);process.exitCode=1});
