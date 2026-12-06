// size: 2000x1250
// out: images/stage4/human_approval/approve_gate.png
// Reader gets: every run_sql waits for approve(sql); a no skips the query but still sends a tool_result with is_error true, describe_table is not gated, and the loop goes on.
ell(330,180,420,150);
text('call claude',330,195,46);
arrow([[330,258],[345,350],[330,442]],{strokeWidth:3});
ell(330,520,420,150);
text('stop_reason?',330,535,46);
arrow([[330,598],[345,740],[330,875]],{strokeWidth:3});
text('end_turn',360,740,40,'start');
rect(60,880,540,170);
text('return the answer',330,945,44);
text('stop: "end_turn"',330,1005,38);
arrow([[520,465],[660,330],[840,322]],{strokeWidth:3});
text('describe_table',620,420,36,'start');
rect(840,170,520,150);
text('run_tool',1100,235,44);
text('not gated',1100,290,36,'middle',GREY);
arrow([[542,520],[645,505],[746,520]],{strokeWidth:3});
text('run_sql',645,560,36);
ell(950,520,400,160);
text('approve(sql)?',950,535,44);
arrow([[1152,520],[1225,505],[1296,520]],{strokeWidth:3});
text('yes',1225,475,36);
rect(1300,430,480,180);
text('run_tool',1540,500,44);
text('rows as tool_result',1540,560,36,'middle',GREY);
highlight(790,885,1130,70);                      // a denial is still a result
arrow([[950,602],[965,700],[950,795]],{stroke:BLUE,strokeWidth:3.4});
text('no',975,710,40,'start',BLUE);
rect(760,800,1180,240);
lines(['{"type": "tool_result",',' "content": "The user did not approve this query.",',' "is_error": true}'],800,870,36,58);
ell(1640,250,400,130);
text('all tool_results',1640,262,38);
arrow([[1362,245],[1400,240],[1438,250]],{strokeWidth:2.6});
arrow([[1640,428],[1650,370],[1640,318]],{strokeWidth:2.6});
arrow([[1945,860],[1960,560],[1840,285]],{strokeWidth:2.6});
arrow([[1640,185],[1480,80],[900,60],[545,155]],{strokeWidth:3});
text('one user message, next turn',1100,125,36);
signature();
