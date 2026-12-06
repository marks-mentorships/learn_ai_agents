// size: 2000x1300
// out: images/stage5/mcp_snowflake/two_servers.png
// Reader gets: Claude Code, Cursor and mcp_agent.py all start the same mcp_server.py over stdio, whose guard and LEARN_READER session hold whichever host calls; the Snowflake-managed server does the same job inside Snowflake over Streamable HTTP.
text('your mcp_server.py, on your machine',60,60,42,'start');
const hosts=[[110,'Claude Code','.mcp.json'],[290,'Cursor','.cursor/mcp.json'],[470,'mcp_agent.py','open_session()']];
hosts.forEach(([y,name,sub])=>{
  rect(60,y,440,140);
  text(name,280,y+62,42);
  text(sub,280,y+112,34,'middle',GREY);
  arrow([[502,y+70],[640,y+70+(350-y-70)*0.4],[796,350+(y-290)*0.3]],{strokeWidth:2.8});
});
text('stdio',650,190,36,'middle',GREY);
highlight(820,375,500,55);                        // the guard runs on every call, from every host
rect(800,220,540,260);
text('mcp_server.py',1070,295,44);
text('check_sql on every call',1070,415,34);
text('SNOWFLAKE_CONNECTION=learn_svc',1070,540,34,'middle',GREY);
arrow([[1342,350],[1450,335],[1556,350]],{strokeWidth:3});
text('as LEARN_READER',1765,555,34);
text('secondary roles NONE',1765,600,34,'middle',GREY);
cyl(1570,200,390,300);
text('LEARN_SNOWFLAKE',1765,380,34);
text('.RAW',1765,425,34,'middle',GREY);

line(60,640,1940,640,{strokeWidth:2.2,strokeLineDash:[22,16]});

text('Snowflake-managed MCP server, inside snowflake',60,720,42,'start');
rect(60,790,440,170);
text('any MCP client',280,860,42);
text('Claude, ChatGPT, Cursor',280,915,34,'middle',GREY);
arrow([[502,875],[650,860],[796,875]],{strokeWidth:3});
text('Streamable HTTP',650,820,34);
text('OAuth or a token',650,935,34,'middle',GREY);
rect(800,770,1140,250);
text('LEARN_SNOWFLAKE.WORK.SQL_MCP',830,835,40,'start');
lines(['sql_exec_tool: SYSTEM_EXECUTE_SQL','read_only: true, query_timeout: 30','runs with the caller\'s role'],830,895,36,50);
text('https://<account_url>/api/v2/databases/<database>/schemas/<schema>/mcp-servers/<name>',60,1100,34,'start',GREY);
text('the server enforces, the host asks',800,1220,42);
signature();
