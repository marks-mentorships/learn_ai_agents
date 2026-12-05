// size: 2000x1100
// out: images/stage0/context_rules/context_window.png
// Reader gets: the agent only knows what is in its context window (your prompt, the rules file, the files you name); anything else it has to guess.
text('context window',760,110,60);
rect(60,150,1420,760,{strokeWidth:3.4});
highlight(570,210,420,90);                       // the rules file, read every time
rect(100,200,420,660); text('prompt',310,270,50);
lines(['fct_orders double','counts refunds.','add a failing test,','fix the join in','int_payments.'],125,360,36,62);
rect(560,200,440,660); text('AGENTS.md',780,270,50);
lines(['- stg_<source>__','  <table>, views','- unique + not_null','  on primary keys','- never the prod','  target'],580,360,36,62);
rect(1040,200,400,660); text('files you name',1240,270,46);
lines(['int_payments','fct_orders'],1075,370,38,80);
arrow([[780,1030],[800,960],[780,880]],{stroke:BLUE,strokeWidth:3.2});
text('read every time',830,1030,42,'start',BLUE);
text('not in context',1740,250,44,'middle',GREY);
text('business rules',1740,350,40);
text('trusted table',1740,420,40);
text('it guesses',1740,520,44);
person(1700,980,{pose:'think',mood:'unsure',s:0.52,look:-1});
signature();
