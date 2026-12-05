// size: 2000x1150
// out: images/stage0/agent_dbt_snowflake/four_steps.png
// Reader gets: an agent builds fct_daily_revenue on Snowflake in four small steps (explore, plan, build, check), each with an output you can read.
const xs=[60,545,1030,1515], bw=425, by=300, bh=380;
highlight(1530,330,390,90);                      // check is the step you never skip
const names=['explore','plan','build','check'];
const outs=[['stripe staging','models and','columns'],['grain, sources,','tests','no code yet'],['fct_daily_revenue','+ yaml tests','dbt build on dev'],['last month total','vs','stg_stripe__charges']];
xs.forEach((x,i)=>{rect(x,by,bw,bh);text(`${i+1} ${names[i]}`,x+bw/2,by+80,56);
  lines(outs[i],x+bw/2,by+180,36,60,'middle');});
[0,1,2].forEach(i=>arrow([[xs[i]+bw+5,by+bh/2],[xs[i]+bw+30,by+bh/2-12],[xs[i+1]-5,by+bh/2]],{strokeWidth:2.8}));
arrow([[1727,290],[1500,150],[1243,290]],{stroke:BLUE,strokeWidth:3.2});
text('wrong? fix one step',1490,120,44,'middle',BLUE);
cyl(1180,820,560,230);
text('snowflake (dev)',1460,990,46);
arrow([[1243,680],[1250,740],[1300,830]],{strokeWidth:2.6});
arrow([[1727,680],[1720,740],[1640,830]],{strokeWidth:2.6});
text('each step: a small output you can read',600,900,40,'middle',GREY);
signature();
