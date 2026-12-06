// size: 2000x1250
// out: images/stage5/mcp_server/server_chain.png
// Reader gets: a tool call travels from the host through the client and stdio into mcp_server.py, where check_sql runs before get_conn() opens Snowflake as LEARN_READER; a blocked query comes back as a ToolError the client reads as is_error.
rect(40,140,330,190);
text('host',205,205,44);
text('Claude Code,',205,260,34,'middle',GREY);
text('Cursor, your loop',205,300,34,'middle',GREY);
arrow([[372,235],[405,228],[438,235]],{strokeWidth:3});
rect(440,140,300,190);
text('MCP client',590,215,44);
text('ClientSession',590,275,36,'middle',GREY);
text('stdio',810,190,36);
arrow([[742,215],[810,205],[876,215]],{strokeWidth:3});
arrow([[876,290],[810,300],[742,290]],{strokeWidth:2.6});
text('result',810,345,34,'middle',GREY);

text('mcp_server.py: MCPServer("learn-snowflake")',1410,70,40);
rect(880,100,1060,560);
ell(1070,250,310,110);
text('run_sql(sql)',1070,262,40);
arrow([[1227,250],[1255,240],[1283,250]],{strokeWidth:3});
highlight(1295,200,320,100);                      // the guard is inside the server
rect(1285,190,340,120);
text('check_sql(sql)',1455,262,40);
arrow([[1455,312],[1465,355],[1455,398]],{strokeWidth:3});
text('ok',1485,365,34,'start');
rect(1305,400,300,120);
text('get_conn()',1455,472,40);
text('first call: connect',1640,450,34,'start',GREY);
text('and prepare; then',1640,490,34,'start',GREY);
text('the same _conn',1640,530,34,'start',GREY);

arrow([[1455,522],[1400,650],[1270,790]],{strokeWidth:3});
cyl(1060,790,420,300);
text('LEARN_SNOWFLAKE',1270,970,36);
text('.RAW',1270,1015,36,'middle',GREY);
lines(['as LEARN_READER','secondary roles NONE','warehouse LEARN_WH','timeout 30 seconds',"query tag 'learn-mcp'"],1530,830,34,50);

arrow([[1290,305],[1060,470],[700,705]],{stroke:BLUE,strokeWidth:3.4});
text('blocked',1000,560,36,'start',BLUE);
rect(40,710,820,380);
lines(['raise ToolError(','  f"Query blocked: {reason}")'],80,780,38,54);
lines(['the client gets is_error=True and','"Error executing tool run_sql:',' Query blocked: first word DELETE',' is not allowed: ..."'],80,920,34,46);
arrow([[200,706],[230,520],[480,334]],{strokeWidth:2.6});
signature();
