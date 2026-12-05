// size: 2000x1150
// out: images/stage0/cortex_code/cortex_code.png
// Reader gets: Cortex Code (CoCo) works in your Snowflake account as your active role, from four places: the Snowsight side panel, CoCo mode, the cortex CLI and CoCo Desktop.
text('in snowsight',480,110,48,'middle',GREY);
text('on your computer',1520,110,48,'middle',GREY);
rect(80,150,800,180); text('side panel',480,225,52); text('sees the open file',480,295,38,'middle',GREY);
rect(80,380,800,180); text('coco mode',480,455,52); text('longer tasks, own sandbox',480,525,38,'middle',GREY);
rect(1120,150,800,180); text('coco desktop',1520,225,52); text('macOS and Windows',1520,295,38,'middle',GREY);
rect(1120,380,800,180); text('cortex CLI',1520,455,52); text('files, bash, git, SQL',1520,525,38,'middle',GREY);
cyl(650,680,700,370);
text('your snowflake account',1000,900,46);
highlight(740,935,520,80);                       // it acts with your role's privileges
text('as your active role',1000,990,46);
arrow([[600,560],[640,640],[720,760]],{strokeWidth:2.8});
arrow([[1400,560],[1360,640],[1280,760]],{stroke:BLUE,strokeWidth:3.2});
text('connection: learn',1420,680,42,'start',BLUE);
text('all four use your account',1000,630,38,'middle',GREY);
signature();
