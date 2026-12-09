// size: 2000x1250
// out: images/stage6/snowflake_intelligence/chat_front_end.png
// Reader gets: Snowflake Intelligence is a chat page in front of the same Cortex Agent, only agents added to the Intelligence object appear in its list, and the agent runs as the person who asks, so their roles and row policies apply.
const ty=frame(40,100,860,540,'browser','ai.snowflake.com');
text('choose an agent',80,ty+65,36,'start',GREY);
rect(80,ty+90,780,90);
text('PAYMENTS_AGENT',470,ty+152,42);
text('ask in plain English',80,ty+250,36,'start',GREY);
rect(80,ty+275,780,90);
text('Which payment method is top?',470,ty+335,36);

rect(1040,100,920,260);
text('SNOWFLAKE_INTELLIGENCE',1500,170,42);
text('_OBJECT_DEFAULT',1500,222,42);
text('an agent shows in the list only',1500,285,34,'middle',GREY);
text('after ADD AGENT',1500,330,34,'middle',GREY);
arrow([[1038,230],[970,225],[904,235]],{strokeWidth:3});
text('list',970,200,36);

arrow([[902,430],[970,470],[1038,520]],{strokeWidth:3});
text('question',915,405,36,'start');
rect(1040,440,920,190);
text('PAYMENTS_AGENT',1500,510,44);
text('the Cortex Agent from the last lesson',1500,570,34,'middle',GREY);
text('plan, call tools, reflect',1500,610,34,'middle',GREY);

arrow([[1500,632],[1510,690],[1500,748]],{strokeWidth:3});
rect(1040,750,540,200);
text('its tools',1310,815,42);
text('semantic view, search',1310,870,34,'middle',GREY);
text('service, tables',1310,915,34,'middle',GREY);
arrow([[1582,850],[1620,845],[1660,850]],{strokeWidth:3});
cyl(1670,730,290,240);
text('your tables',1815,870,36);

highlight(330,830,690,90);                        // the point of the lesson
person(170,1200,{s:0.52,pose:'wave',mood:'happy'});
text('runs as the person who asks',350,892,46,'start');
lines(['their roles and row access policies apply:','two people, same question,','can see different rows'],350,985,38,56);
signature();
