// size: 2000x1250
// out: images/stage2/tool_schemas/two_halves.png
// Reader gets: a tool has two halves, a function in your code that Claude never sees and a definition Claude reads to pick the tool and write its input.
text('claude never sees this',490,80,40,'middle',GREY);
text('claude reads only this',1510,80,40,'middle',GREY);
let ty=frame(60,110,860,640,'editor','your code');
lines(['def run_sql(conn, sql):','    cur.execute(sql)','    rows = cur.fetchmany(50)','    return {"columns": ...,','            "rows": rows}','','def describe_table(conn, table):','    DESCRIBE TABLE ...'],95,ty+75,38,58);
ty=frame(1080,110,860,640,'editor','the definition');
highlight(1100,ty+90,700,300);                   // the description is what Claude chooses on
lines(['name: "run_sql"','description:','  "Run one read-only SELECT','   query on Snowflake ...','   Always use fully qualified','   table names."','input_schema:','  sql: string, required'],1115,ty+75,38,58);
rect(460,880,1100,220);
text('tool_use',1010,940,44);
lines(['name: "describe_table"','input: {"table": "LEARN_SNOWFLAKE.RAW.RAW_ORDERS"}'],500,1005,36,56);
arrow([[1700,760],[1690,880],[1570,970]],{stroke:BLUE,strokeWidth:3.4});
text('claude picks',1720,900,42,'start',BLUE);
arrow([[455,990],[320,920],[300,765]],{strokeWidth:3});
text('your code runs it',60,1070,42,'start');
signature();
