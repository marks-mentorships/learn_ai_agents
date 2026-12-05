// size: 2000x1100
// out: images/stage0/verify_output/check_before_trust.png
// Reader gets: the agent says it is done, but the fan-out check shows 1,204 rows for 1,180 orders; trust the check, not the message.
text('agent says',360,130,42,'middle',GREY);
rect(80,170,560,190);
line(200,360,170,440,{strokeWidth:3}); line(170,440,290,360,{strokeWidth:3});
text('"done, it all works"',360,280,46);
text('not proof',360,520,46);
text('trust the checks',80,640,46,'start');
lines(['- tests pass','- totals reconcile','- rows = distinct keys','- small diff'],100,720,40,70);
const ty=frame(760,100,1180,420,'editor','fan-out check');
lines(['select count(*),','       count(distinct order_id)',"from {{ ref('fct_orders') }};"],800,ty+90,38,62);
rect(760,600,420,100); rect(1180,600,760,100);
text('count(*)',970,665,40); text('count(distinct order_id)',1560,665,40);
highlight(775,712,1150,90);                      // the two numbers that disagree
rect(760,700,420,110); rect(1180,700,760,110);
text('1,204',970,775,50); text('1,180',1560,775,50);
arrow([[1250,880],[1270,850],[1260,815]],{stroke:BLUE,strokeWidth:3.2});
text('24 extra rows: a bad join',1260,930,44,'middle',BLUE);
signature();
