// size: 2000x1150
// out: images/stage2/tool_round_trip/two_calls.png
// Reader gets: answer() makes exactly two calls: call 1 asks for run_sql, your code runs it on Snowflake, and call 2 sends the result back so Claude can answer with 99.
rect(60,180,340,200);
text('question',230,250,46);
text('how many rows in',230,310,36);
text('RAW_ORDERS?',230,355,36);
arrow([[400,280],[440,262],[480,280]],{strokeWidth:3});
ell(640,280,320,180);
text('call 1',640,275,50);
text('claude',640,325,38,'middle',GREY);
arrow([[800,280],[880,252],[958,280]],{strokeWidth:3});
text('tool_use',870,205,40);
rect(960,170,440,220);
text('your code',1180,235,46);
text('run_sql(conn, sql)',1180,300,38);
text('SELECT COUNT(*) ...',1180,355,36,'middle',GREY);
arrow([[1400,280],[1490,252],[1570,280]],{strokeWidth:3});
text('run',1490,225,40);
cyl(1580,150,300,260);
text('snowflake',1730,265,44);
text('RAW_ORDERS',1730,330,36);
highlight(1540,470,380,130);                     // the real number Claude did not have
lines(['{"columns": ["N"],',' "rows": [[99]]}'],1570,520,38,58);
arrow([[1620,620],[1450,770],[1190,820]],{stroke:BLUE,strokeWidth:3.4});
text('tool_result',1560,780,42,'start',BLUE);
ell(1000,840,340,200);
text('call 2',1000,830,50);
text('claude',1000,880,38,'middle',GREY);
text('sends: question, first',1000,1000,36,'middle',GREY);
text('reply, the results',1000,1045,36,'middle',GREY);
arrow([[830,840],[720,810],[600,840]],{strokeWidth:3});
rect(60,740,540,200);
text('answer',330,805,46);
text('"There are 99 rows in',330,865,36);
text('...RAW_ORDERS."',330,910,36);
arrow([[600,370],[560,560],[430,735]],{strokeWidth:2.6});
text('no tool_use: return the text',620,560,36,'start',GREY);
text('no third call',330,1010,38,'middle',GREY);
signature();
