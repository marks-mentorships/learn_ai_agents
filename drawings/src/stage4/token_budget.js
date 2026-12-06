// size: 2000x1300
// out: images/stage4/budgets_approval/token_budget.png
// Reader gets: each reply's usage adds to a running total, the check comes after the call and before the tools, so the call that crosses 20,000 ends the run with stop "budget".
text('tokens += reply.usage.input_tokens + reply.usage.output_tokens',60,80,40,'start');
const base=760, k=0.02;
const calls=[[330,2400,300,2700],[630,4900,400,8000],[930,7600,500,16100],[1230,9800,600,26500]];
highlight(1140,215,180,150);                     // the part over the budget
line(190,base,1500,base,{strokeWidth:2.6});
calls.forEach(([x,inp,out,total],i)=>{
  const h=total*k;
  rect(x-85,base-h,170,h);
  text(total.toLocaleString('en-US'),x,base-h-18,40);
  text('call '+(i+1),x,base+50,40);
  text('+'+inp.toLocaleString('en-US')+' in',x,base+95,34,'middle',GREY);
  text('+'+out.toLocaleString('en-US')+' out',x,base+135,34,'middle',GREY);
});
line(190,base-20000*k,1500,base-20000*k,{strokeWidth:2.6,strokeLineDash:[22,16]});
text('max_total_tokens = 20,000',200,base-20000*k-18,38,'start');
arrow([[1330,300],[1440,280],[1555,320]],{stroke:BLUE,strokeWidth:3.4});
rect(1560,260,400,250);
text('stop: "budget"',1760,330,42);
text('tokens: 26,500',1760,390,38);
text('tools not run,',1760,440,34,'middle',GREY);
text('no 5th call',1760,480,34,'middle',GREY);
text('putting it together, each run_sql in calls 1 to 3 goes through:',60,980,36,'start',GREY);
rect(200,1010,300,110);
text('check_sql',350,1080,42);
arrow([[502,1065],[560,1050],[618,1065]],{strokeWidth:3});
ell(800,1065,360,120);
text('approve(sql)?',800,1078,40);
arrow([[982,1065],[1040,1050],[1098,1065]],{strokeWidth:3});
text('yes',1040,1025,34);
rect(1100,1010,300,110);
text('run_sql',1250,1080,42);
arrow([[350,1122],[360,1160],[350,1198]],{strokeWidth:2.6});
text('blocked: is_error result',350,1240,34);
arrow([[800,1127],[810,1162],[800,1198]],{strokeWidth:2.6});
text('no: is_error result',800,1240,34);
signature();
