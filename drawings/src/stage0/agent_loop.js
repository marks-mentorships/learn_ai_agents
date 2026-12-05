// size: 2000x1100
// out: images/stage0/what_is_agent/agent_loop.png
// Reader gets: an agent is a model in a loop: it reads the goal, thinks, calls a tool, reads the result and thinks again until the task is done.
highlight(860,520,280,90);                       // the loop is the point
rect(60,420,380,200);
text('goal',250,495,58);
text('fix fct_orders',250,570,40);
ell(1000,260,340,150); text('think',1000,278,54);
ell(1340,800,380,150); text('call a tool',1340,818,50);
ell(660,800,400,150); text('read the result',660,818,46);
text('dbt build',1340,935,40,'middle',GREY);
text('1 test failed',660,935,40,'middle',GREY);
text('the loop',1000,580,58);
arrow([[1170,290],[1320,420],[1360,720]],{strokeWidth:3});
arrow([[1150,850],[1000,900],[870,850]],{strokeWidth:3});
arrow([[640,720],[680,420],[830,290]],{strokeWidth:3});
arrow([[440,470],[620,280],[825,250]],{strokeWidth:3});
arrow([[1170,240],[1380,200],[1580,430]],{stroke:BLUE,strokeWidth:3.4});
text('done',1440,180,46,'middle',BLUE);
rect(1560,440,380,180);
text('answer',1750,515,58);
text('tests pass',1750,585,40);
signature();
