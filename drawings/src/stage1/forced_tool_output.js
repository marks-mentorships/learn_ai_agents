// size: 2000x1100
// out: images/stage1/forced_tool/forced_tool_output.png
// Reader gets: when tool_choice forces record_question, the reply is a tool_use block whose input is a dict with metric, table and filters.
rect(60,120,740,220);
lines(['"How many completed orders','are in raw_orders?"'],430,210,40,64,'middle');
arrow([[430,345],[445,390],[430,440]],{strokeWidth:2.8});
rect(60,450,740,380);
text('claude',430,520,54);
lines(['tools=[record_question]'],95,610,36);
highlight(80,650,640,150);                       // forcing the call is the trick
lines(['tool_choice={"type": "tool",','  "name": "record_question"}'],95,710,36,62);
const ty=frame(940,120,1000,710,'editor','reply.content');
lines(['type: "tool_use"','name: "record_question"','input: {','  "metric": "count of orders",','  "table": "RAW_ORDERS",','  "filters": [','    "status = \'completed\'"','  ]','}'],975,ty+80,36,62);
arrow([[805,640],[870,600],[935,640]],{stroke:BLUE,strokeWidth:3.4});
text('forced',862,580,36,'middle',BLUE);
text('no text answer to parse',430,920,40,'middle',GREY);
text('input is already a dict',1440,920,40,'middle',GREY);
signature();
