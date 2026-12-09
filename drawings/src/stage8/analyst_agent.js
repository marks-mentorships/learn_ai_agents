// size: 2000x1450
// out: images/stage8/capstone_brief/analyst_agent.png
// Reader gets: answer() runs prepare and builds the system prompt once, with schema_context and the cents sentence, then loops: each run_sql goes through check_sql as LEARN_READER and is listed in sql, and the token budget ends the run before that reply's tools run.
text('answer(client, conn, question)',60,75,44,'start');
rect(40,110,640,330);
text('once, before the loop',360,165,36,'middle',GREY);
text('1. prepare(conn)',70,230,42,'start');
lines(['as LEARN_READER, roles NONE','LEARN_WH, 30-second timeout',"query tag 'learn-agent'"],70,290,34,46);
arrow([[360,442],[368,455],[360,468]],{strokeWidth:2.6});
rect(40,470,640,420);
highlight(55,605,610,215);                         // the map and the unit the agent starts with
text('2. system prompt',70,535,42,'start');
lines(['SYSTEM rules','schema_context(conn):','  RAW_ORDERS: ID NUMBER, ...','  RAW_PAYMENTS: ...','every amount column is in cents'],70,590,34,50);
text('built once, same on every call',360,860,34,'middle',GREY);

rect(780,110,1180,1040);
text('the loop: up to max_turns = 8 calls',1370,170,42);
arrow([[684,700],[740,520],[828,310]],{strokeWidth:3});
ell(1090,300,520,110);
text('messages.create',1090,313,40);
text('system, tools, max_tokens=1024',1090,385,34,'middle',GREY);
arrow([[1352,300],[1400,296],[1448,300]],{strokeWidth:3});
ell(1660,300,420,110);
text('stop_reason?',1660,313,40);
lines(['any other stop:','return the answer'],1930,395,34,40,'end',GREY);
arrow([[1560,352],[1570,430],[1560,508]],{strokeWidth:3});
text('tool_use',1535,440,34,'end');
ell(1660,560,420,110);
text('tokens > 20,000?',1660,573,38);
text('yes: stop "budget"',1425,555,34,'end');
text('before the tools run',1425,600,34,'end',GREY);
arrow([[1660,616],[1670,680],[1660,746]],{strokeWidth:3});
text('no',1700,690,34,'start');

rect(820,760,1100,350);
text('run every tool_use block',1370,812,40);
rect(850,850,500,170);
text('run_sql(sql)',1100,905,40);
lines(['check_sql first, then','runs as LEARN_READER'],1100,955,34,44,'middle',GREY);
rect(1410,850,480,170);
text('describe_table',1650,905,40);
text('not listed in sql',1650,965,34,'middle',GREY);
text('blocked: is_error result, Claude reads why',1370,1075,34,'middle');
arrow([[900,1112],[820,1170],[700,1226]],{strokeWidth:2.6});
text('each statement is added',900,1195,34,'start');

rect(40,1230,1170,170);
text('sql: ["SELECT ...", "DELETE ..."]',70,1295,38,'start');
text('every run_sql statement, blocked ones too',70,1350,34,'start',GREY);
lines(['returns answer, sql,','turns, stop, tokens'],1260,1290,36,48,'start',GREY);
signature();
