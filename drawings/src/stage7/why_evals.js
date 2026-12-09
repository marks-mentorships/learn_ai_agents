// size: 2000x1250
// out: images/stage7/why_evals/one_run_not_enough.png
// Reader gets: the same question can come back as different SQL and wording on every run, so one run proves little; an eval keeps many questions with true answers, grades each one and gives a pass rate.
rect(40,150,520,200);
lines(['How many orders','are completed?'],300,230,42,56,'middle');
text('the same question',300,125,36,'middle',GREY);
[[110,"STATUS = 'completed'",'There are 67 completed orders.','run 1'],[300,"STATUS LIKE 'compl%'",'- 67 completed orders','run 2']].forEach(([y,sql,ans,tag],i)=>{
  arrow([[562,250],[620,y+(i?100:40)],[690,y+70]],{strokeWidth:3});
  rect(700,y,560,140);
  text(tag+' writes',730,y+48,34,'start',GREY);
  text(sql,730,y+110,38,'start');
  arrow([[1262,y+70],[1290,y+66],[1318,y+70]],{strokeWidth:3});
  rect(1320,y,640,140);
  text(ans,1640,y+82,36);
});
text('both are right, worded differently: one run proves little',1000,540,38,'middle',GREY);
line(40,590,1960,590,{strokeWidth:2.2});
text('so keep many questions, grade each one, count the passes',1000,660,44);

rect(60,720,520,260);
text('cases',320,785,46);
text('eval_set.py',320,835,36,'middle',GREY);
text('a question and its true',320,895,34,'middle',GREY);
text('answer, computed by SQL',320,938,34,'middle',GREY);
arrow([[582,850],[660,845],[738,850]],{strokeWidth:3});
rect(740,720,520,260);
text('runner',1000,785,46);
text('run_evals.py',1000,835,36,'middle',GREY);
text('asks the agent every',1000,895,34,'middle',GREY);
text('question, grades each',1000,938,34,'middle',GREY);
arrow([[1262,850],[1340,845],[1418,850]],{strokeWidth:3});
rect(1420,720,520,260);
text('grader',1680,785,46);
text('grade.py',1680,835,36,'middle',GREY);
text('is the answer right?',1680,895,34,'middle',GREY);
text('pass or fail, with a reason',1680,938,34,'middle',GREY);
highlight(740,1075,520,130);                      // the number you compare
arrow([[1000,982],[1010,1030],[1000,1075]],{strokeWidth:3});
ell(1000,1140,520,130);
text('pass rate: 5 of 6',1000,1155,44);
text('compare it before and',130,1120,36,'start',GREY);
text('after you change the agent',130,1168,36,'start',GREY);
signature();
