// size: 2000x1100
// out: images/stage0/tools_mcp/tool_round_trip.png
// Reader gets: the agent asks for a tool call, the MCP server runs it against the dbt project, and the result comes back into the agent's context.
rect(60,160,640,780);
text('agent',380,240,60);
line(60,280,700,282,{strokeWidth:2.2});
text('context',380,340,40,'middle',GREY);
lines(['you: list the staging','models for stripe'],100,420,36,56);
lines(['tool call: list models'],100,580,36);
text('result:',100,690,36,'start');
highlight(90,720,420,80);                        // the result lands back in context
text('stg_stripe__charges',100,775,38,'start');
rect(860,400,440,260);
text('dbt MCP',1080,505,58);
text('uvx dbt-mcp',1080,590,38,'middle',GREY);
rect(1460,360,480,340);
text('dbt project',1700,460,54);
text('on snowflake',1700,540,42,'middle',GREY);
text('staging models',1700,620,40);
arrow([[700,420],[780,380],[860,440]],{strokeWidth:3});
text('1 ask',780,340,44);
arrow([[1300,470],[1380,420],[1460,470]],{strokeWidth:3});
text('2 run',1380,380,44);
arrow([[1700,700],[1400,880],[710,820]],{stroke:BLUE,strokeWidth:3.4});
text('3 result',1250,940,46,'middle',BLUE);
signature();
