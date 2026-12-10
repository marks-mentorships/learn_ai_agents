// size: 2000x900
// out: images/stage6/mcp_tools_ai_gateway/two_directions.png
// Reader gets: MCP runs in two directions in Snowflake: a managed MCP server lets outside clients in to your data, the MCP and tools page lets CoCo and agents out to third-party tools, and the AI Gateway governs access with USAGE and MONITOR.
rect(440,110,1120,700,{strokeLineDash:[20,14],strokeWidth:2.6});
text('your snowflake account',1000,160,40,'middle',GREY);

rect(40,260,340,170);
text('claude, cursor',210,335,42);
text('an outside client',210,385,34,'middle',GREY);
arrow([[384,345],[420,340],[476,345]],{strokeWidth:3});
text('calls in',210,480,36,'middle',GREY);

rect(470,190,490,300);
text('MCP SERVER',715,250,46);
text('PAYMENTS_MCP',710,297,36,'middle',GREY);
line(500,320,930,320,{strokeWidth:2.2});
text('tool: CORTEX_AGENT_RUN',710,375,34);
text('GRANT USAGE on the server',715,425,32);
text('and on each tool',710,470,34);
arrow([[710,492],[715,530],[710,566]],{strokeWidth:3});
cyl(540,570,340,200);
text('the agent and',710,690,34);
text('its tables',710,735,34);

rect(1000,190,480,300);
text('CoCo, Cortex Agents',1240,255,42);
text('an admin enables servers',1240,330,34,'middle',GREY);
text('on the MCP & Tools page',1240,375,34,'middle',GREY);
text('and picks the tools',1240,420,34,'middle',GREY);
arrow([[1484,340],[1560,335],[1630,340]],{stroke:BLUE,strokeWidth:3.2});
rect(1630,260,330,170);
text('github, slack',1795,335,40);
text('third-party servers',1795,385,31,'middle',GREY);
text('goes out to tools',1800,480,36,'middle',GREY);

arrow([[1240,492],[1245,525],[1240,556]],{strokeWidth:3});
highlight(1000,575,470,65);                        // the governance layer
rect(980,565,540,215);
text('AI GATEWAY: SNOWFLAKE',1250,625,38);
text('USAGE: send requests',1250,690,34);
text('MONITOR: read usage and traces',1250,740,32);
signature();
