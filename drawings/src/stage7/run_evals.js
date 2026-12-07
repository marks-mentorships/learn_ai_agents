// size: 2000x1250
// out: images/stage7/grading_answers/run_evals.png
// Reader gets: run_evals sends only each case's question to the agent, grades the answer against the expected value that SQL computed, turns an exception into a failed case and goes on, and ends with the pass count.
rect(40,120,560,780);
text('cases (build_cases ran each sql)',320,90,36,'middle',GREY);
[['order_count','COUNT(*)','99'],['completed_orders','COUNT(*) where completed','67'],['credit_card_total','SUM(AMOUNT) / 100','871']].forEach(([id,sql,exp],i)=>{
  const y=175+i*240;
  text(id,70,y+50,42,'start');
  text('sql: '+sql,70,y+110,34,'start',GREY);
  text('expected: '+exp,70,y+170,40,'start');
  if(i<2)line(60,y+208,580,y+208,{strokeWidth:2});
});
lines(['sql and expected stay here:','the agent only sees the','question, unchanged'],40,980,38,56,'start',GREY);

arrow([[602,215],[680,210],[758,215]],{strokeWidth:3});
text('question',680,185,34);
rect(760,120,540,190);
text('agent(client, conn, question)',1030,175,34);
text('run_agent by default',1030,228,34,'middle',GREY);
text('inside try:',1030,272,34,'middle',GREY);

arrow([[1030,312],[1040,370],[1030,428]],{strokeWidth:3});
text('answer',1070,378,36,'start');
rect(760,430,540,190);
text('grade(answer, expected)',1030,505,40);
text('a number within 1%?',1030,560,34,'middle',GREY);
arrow([[602,520],[680,515],[758,520]],{strokeWidth:3});
text('expected',680,495,34);

highlight(1415,175,540,70);                        // the exception does not end the run
arrow([[1302,215],[1350,200],[1398,215]],{stroke:BLUE,strokeWidth:3.4});
rect(1400,120,560,320,{strokeLineDash:[18,14]});
text('the agent call raises',1680,210,40);
lines(['answer is "", passed is False,','reason "error: RuntimeError:','API timed out"','counted in total; next case'],1420,285,34,48);

arrow([[1030,622],[1040,680],[1030,728]],{strokeWidth:3});
arrow([[1680,442],[1690,590],[1680,728]],{strokeWidth:3});
rect(700,730,1260,420);
text('results, in the order of the cases',1330,790,38);
[['order_count','passed','found 99, expected 99'],['completed_orders','failed','error: RuntimeError: API timed out'],['credit_card_total','passed','found 871, expected 871']].forEach(([id,v,r],i)=>{
  const y=845+i*78;
  text(id,740,y+30,38,'start');
  text(v,1160,y+30,38,'start');
  text(r,1330,y+30,34,'start',GREY);
});
highlight(735,1075,720,62);                        // the number you compare
text('passed 2, total 3, pass_rate 0.667',750,1122,42,'start');
signature();
