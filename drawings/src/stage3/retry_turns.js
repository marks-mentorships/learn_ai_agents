// size: 2000x1250
// out: images/stage3/errors_recovery/retry_turns.png
// Reader gets: a failed query comes back as a tool_result with is_error true, Claude reads the error, looks up the real table and retries until it answers 99.
text('turn',100,110,38,'middle',GREY);
text('claude asks (tool_use)',590,110,38,'middle',GREY);
text('you send back (tool_result)',1510,110,38,'middle',GREY);
const rows=[150,410,670,930], RH=170;
highlight(1115,165,810,130);                     // the error goes back as a result
const ask=[['SELECT COUNT(*) FROM','  LEARN_SNOWFLAKE.RAW.RAW_ORDER'],['SHOW TABLES IN SCHEMA','  LEARN_SNOWFLAKE.RAW'],['SELECT COUNT(*) FROM','  LEARN_SNOWFLAKE.RAW.RAW_ORDERS'],['"RAW_ORDER does not exist;','  RAW_ORDERS has 99 rows."']];
const got=[['is_error: true','"Object ...RAW_ORDER does not exist"'],['RAW_CUSTOMERS, RAW_ORDERS,','RAW_PAYMENTS, ORDER_EVENTS'],['{"columns": ["COUNT(*)"],',' "rows": [[99]]}'],['(no tool: stop_reason end_turn)']];
rows.forEach((y,i)=>{
  text(String(i+1),100,y+105,50);
  rect(180,y,840,RH);
  lines(ask[i],210,y+75,38,58);
  rect(1100,y,840,RH);
  lines(got[i],1130,y+75,38,58,'start',i===3?GREY:INK);
  if(i<3)arrow([[1020,y+85],[1060,y+70],[1098,y+85]],{strokeWidth:2.6});
});
arrow([[1300,rows[0]+RH+5],[1000,rows[1]-50],[720,rows[1]-5]],{stroke:BLUE,strokeWidth:3.4});
text('claude reads the error',1340,rows[0]+RH+60,36,'start',BLUE);
arrow([[1300,rows[1]+RH+5],[1000,rows[2]-50],[720,rows[2]-5]],{strokeWidth:2.6});
arrow([[1300,rows[2]+RH+5],[1000,rows[3]-50],[720,rows[3]-5]],{strokeWidth:2.6});
signature();
