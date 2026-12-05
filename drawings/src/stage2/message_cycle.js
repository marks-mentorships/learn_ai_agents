// size: 2000x1350
// out: images/stage2/tool_use_cycle/message_cycle.png
// Reader gets: Claude's reply asks with a tool_use block, your next user message answers with a tool_result whose tool_use_id matches that block's id, and then Claude answers in text.
const X=280, CW=1180;
text('user',80,125,42,'start');
rect(X,70,CW,90);
text('"How many rows are in LEARN_SNOWFLAKE.RAW.RAW_ORDERS?"',X+30,128,36,'start');

text('assistant',80,265,42,'start');
rect(X,210,CW,290);
lines(['{type: "text", text: "I will count the rows."}','{type: "tool_use", id: "toolu_01A",','   name: "run_sql",','   input: {"sql": "SELECT COUNT(*) FROM ...RAW_ORDERS"}}'],X+30,268,36,62);
text('stop_reason:',X+CW+50,330,36,'start',GREY);
text('"tool_use"',X+CW+50,380,36,'start',GREY);

highlight(X+10,640,CW-20,150);                   // the result answers the call
text('user',80,700,42,'start');
rect(X,620,CW,190);
lines(['{type: "tool_result", tool_use_id: "toolu_01A",','   content: \'{"columns": ["N"], "rows": [[99]]}\'}'],X+30,700,36,62);

text('assistant',80,945,42,'start');
rect(X,890,CW,150);
lines(['{type: "text", text: "There are 99 rows','   in LEARN_SNOWFLAKE.RAW.RAW_ORDERS."}'],X+30,950,36,62);
text('stop_reason:',X+CW+50,950,36,'start',GREY);
text('"end_turn"',X+CW+50,1000,36,'start',GREY);

ell(745,318,210,70,{strokeWidth:2.4});
ell(965,688,210,70,{strokeWidth:2.4});
arrow([[820,350],[960,480],[965,650]],{stroke:BLUE,strokeWidth:3.4});
text('same id',1020,590,42,'start',BLUE);
text('call 2 sends the first three messages, in this order',1000,1170,40,'middle',GREY);
signature();
