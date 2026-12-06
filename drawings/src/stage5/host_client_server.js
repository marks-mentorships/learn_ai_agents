// size: 2000x1300
// out: images/stage5/mcp_basics/host_client_server.png
// Reader gets: the host holds Claude and the conversation and opens one client per server; over stdio the server gets only a tool name and arguments, and sends back a result with content and is_error.
text('host: Claude Code, Cursor or mcp_agent.py',440,80,40);
rect(60,110,760,700);
ell(440,215,520,130);
text('claude, the model',440,230,44);
rect(110,320,660,200);
text('the conversation',440,385,44);
text('system prompt, messages,',440,440,36,'middle',GREY);
text('tool_use, tool_result',440,485,36,'middle',GREY);
rect(110,590,660,170);
text('client: ClientSession',440,660,44);
text('one client per server',440,715,36,'middle',GREY);

text('server: mcp_server.py',1590,80,40);
rect(1240,110,700,700);
text('MCPServer("learn-snowflake")',1590,200,40);
rect(1330,260,520,120);
text('describe_table(table)',1590,335,40);
rect(1330,420,520,120);
text('run_sql(sql)',1590,495,40);
text('never sees',1590,660,38,'middle',GREY);
text('the conversation',1590,710,38,'middle',GREY);

text('tools/call on stdin',1030,610,34);
arrow([[822,640],[1030,628],[1236,640]],{strokeWidth:3});
arrow([[1236,720],[1030,732],[822,720]],{strokeWidth:3});
text('result on stdout',1030,780,34);
text('JSON-RPC 2.0',1030,555,36,'middle',GREY);

text('what the server gets',60,900,38,'start',GREY);
highlight(75,945,860,95);                        // all the server ever sees
rect(60,920,900,260);
lines(['{"name": "run_sql",',' "arguments": {"sql":','   "SELECT COUNT(*) FROM','    LEARN_SNOWFLAKE.RAW.RAW_ORDERS"}}'],90,980,36,50);
text('what the host gets back',1040,900,38,'start',GREY);
rect(1040,920,900,260);
lines(['content: [TextContent(type="text",','  text=the dict as JSON:','  {"columns": ["N"], "rows": [[99]]})]','is_error: False'],1070,980,36,50);
signature();
