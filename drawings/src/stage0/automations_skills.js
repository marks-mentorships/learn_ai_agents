// size: 2000x1150
// out: images/stage0/cortex_code/automations_skills.png
// Reader gets: a CoCo automation is a prompt on a schedule, stored as an AGENT TASK that runs in a sandbox as your default role, and the Skills and plugins page lists skills, which Snowsight runs, and plugins, which it does not.
text('a CoCo automation',500,95,44,'middle',GREY);
rect(40,130,920,170);
text('your prompt',500,200,46);
text('summarize yesterday\'s failed loads',500,262,38,'middle',GREY);
arrow([[500,302],[510,340],[500,378]],{strokeWidth:3});
highlight(60,400,880,80);                        // the object that holds the schedule
rect(40,390,920,200);
text('AGENT TASK',500,455,50);
text('in USER$.PUBLIC, daily at 9am',500,515,38);
text('no warehouse needed',500,565,34,'middle',GREY);
arrow([[500,592],[510,630],[500,668]],{strokeWidth:3});
rect(40,670,920,230);
text('runs in a snowflake sandbox',500,740,44);
text('as your default role',500,800,44);
text('no approval prompts during the run',500,862,34,'middle',GREY);
arrow([[500,902],[510,940],[500,978]],{strokeWidth:3});
rect(40,980,920,120);
text('a thread for each run',500,1040,42);
text('open it later, kept two months',500,1082,34,'middle',GREY);

text('Snowsight',1500,95,44,'middle',GREY);
const ty=frame(1040,130,920,600,'browser','AI & ML / Skills and plugins');
highlight(1075,ty+35,850,140);                    // the point of the page
rect(1080,ty+40,840,130);
text('skills',1500,ty+100,46);
text('type / to run one, share by link',1500,ty+150,34,'middle',GREY);
rect(1080,ty+210,840,130,{strokeLineDash:[18,14]});
text('plugins',1500,ty+270,46);
text('listed here, not usable in the chat',1500,ty+320,34,'middle',GREY);
text('browse, change access and owner,',1500,ty+410,34,'middle',GREY);
text('or delete a skill',1500,ty+455,34,'middle',GREY);
arrow([[1500,795],[1500,770],[1500,742]],{stroke:BLUE,strokeWidth:3.2});
text('CoCo in Snowsight runs skills only',1500,845,40,'middle',BLUE);
rect(1040,900,920,150);
text('CoWork automations',1500,955,42);
text('email a report, hourly to monthly',1500,1000,34,'middle',GREY);
text('same EXECUTE AGENT TASK privilege',1500,1038,34,'middle',GREY);
signature();
