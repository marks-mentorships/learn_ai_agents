// size: 2000x1250
// out: images/stage6/cortex_agents/agent_object.png
// Reader gets: a Cortex Agent is an object that holds a model, instructions, tools and a budget, and Snowflake runs the plan, tools, reflect loop that you wrote yourself in Stage 3.
rect(40,120,440,270);
text('your request',260,185,44);
lines(['POST .../agents/','PAYMENTS_AGENT:run'],260,250,38,50,'middle');
text('messages, stream',260,365,34,'middle',GREY);
arrow([[482,255],[510,248],[538,255]],{strokeWidth:3});

text('CREATE AGENT PAYMENTS_AGENT',930,95,40);
rect(540,120,780,760);
highlight(560,175,740,200);                       // the loop is the part Snowflake runs
text('snowflake runs this loop',930,215,36,'middle',GREY);
[[680,'plan'],[930,'call tools'],[1180,'reflect']].forEach(([x,t])=>{ ell(x,300,200,110); text(t,x,313,40); });
arrow([[782,300],[805,296],[826,300]],{strokeWidth:3});
arrow([[1032,300],[1055,296],[1076,300]],{strokeWidth:3});
arrow([[1180,362],[930,440],[680,362]],{strokeWidth:3});
text('again',930,415,36);
text('or ask you a question, or answer',930,490,34,'middle',GREY);
line(560,530,1300,530,{strokeWidth:2.2});
text('the agent object holds',560,585,36,'start',GREY);
lines(['model: orchestration: auto','instructions: text for the agent','tools and tool_resources','budget: 30 seconds, 16000 tokens'],570,650,38,56);

rect(40,520,440,360);
text('you read the stream',260,580,38);
lines(['response.text.delta','response.tool_use','response.tool_result','response','done'],70,640,34,48);
arrow([[540,780],[500,790],[482,800]],{strokeWidth:2.6});

arrow([[1322,300],[1370,260],[1418,240]],{strokeWidth:3});
rect(1420,120,540,200);
text('PaymentsAnalyst',1690,185,42);
text('cortex_analyst_text_to_sql',1690,240,34,'middle',GREY);
text('writes SQL for a question',1690,290,34,'middle',GREY);
arrow([[1690,322],[1700,350],[1690,378]],{strokeWidth:3});
rect(1420,380,540,180);
text('semantic_view',1690,440,40);
text('PAYMENTS_SV, says what',1690,495,34,'middle',GREY);
text('the columns mean',1690,538,34,'middle',GREY);
arrow([[1690,562],[1700,590],[1690,618]],{strokeWidth:3});
cyl(1490,620,400,260);
text('LEARN_SNOWFLAKE',1690,775,36);
text('.RAW tables',1690,822,34,'middle',GREY);

arrow([[1322,700],[1370,880],[1418,950]],{strokeWidth:2.6,strokeLineDash:[14,12]});
rect(1420,900,540,200,{strokeLineDash:[18,14]});
text('cortex_search',1690,965,40);
text('search_service: finds',1690,1020,34,'middle',GREY);
text('passages in documents',1690,1065,34,'middle',GREY);
text('a second tool_spec, added by name',1230,1150,34,'middle',GREY);
text('tool_resources match each tool by its name',1230,1200,34,'middle',GREY);
signature();
