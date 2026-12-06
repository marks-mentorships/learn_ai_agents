// size: 2000x1300
// out: images/stage5/mcp_agent/mcp_tools_loop.png
// Reader gets: one session per run lists the server's tools, to_anthropic_tool turns each into name, description and input_schema, and inside the Stage 3 loop every tool_use goes to session.call_tool with is_error copied into the tool_result.
rect(40,60,860,170);
text('open_session(DEFAULT_SERVER)',470,130,40);
text('once per run: one process, one connection',470,190,34,'middle',GREY);
arrow([[470,232],[480,265],[470,298]],{strokeWidth:3});
rect(40,300,860,110);
text('session.list_tools()',470,370,40);
arrow([[470,412],[480,445],[470,478]],{strokeWidth:3});
rect(40,480,860,290);
text('to_anthropic_tool(tool)',470,540,40);
highlight(60,690,820,60);                          // the only field whose name changes
[['tool.name','"name"',620],['tool.description','"description"',670],['tool.input_schema','"input_schema"',730]].forEach(([a,b,y])=>{
  text(a,80,y,36,'start');
  text('->',470,y,36);
  text(b,520,y,36,'start');
});

arrow([[902,560],[1000,380],[1100,190]],{strokeWidth:3});
text('tools',1075,340,36,'start');
ell(1420,150,640,150);
text('client.messages.create',1420,165,42);
text('tools=tools, max_tokens=1024',1420,265,34,'middle',GREY);
arrow([[1420,290],[1430,320],[1420,352]],{strokeWidth:3});
ell(1420,420,380,130);
text('stop_reason?',1420,435,42);
arrow([[1420,487],[1430,530],[1420,578]],{strokeWidth:3});
text('tool_use',1445,540,34,'start');
rect(1060,580,720,230);
text('run_tool(session, ...)',1420,645,40);
lines(['await session.call_tool(','  block.name, block.input)'],1110,710,36,50);
arrow([[1420,812],[1435,855],[1420,898]],{stroke:BLUE,strokeWidth:3.4});
text('result.is_error',1450,865,34,'start',BLUE);
rect(1060,900,880,200);
lines(['{"type": "tool_result", "content": text,',' "is_error": True}   when is_error'],1090,970,36,56);
arrow([[1942,960],[1965,600],[1735,170]],{strokeWidth:2.6});
text('next turn',1680,470,34,'start',GREY);

arrow([[1240,460],[990,700],[905,900]],{strokeWidth:3});
text('end_turn',1000,880,36,'start');
rect(40,900,860,200);
lines(['{"answer": "RAW_ORDERS has 99 rows.",',' "turns": 2, "stop": "end_turn"}'],70,970,36,56);
text('or "max_turns" after max_turns = 8 calls',70,1160,34,'start',GREY);
signature();
