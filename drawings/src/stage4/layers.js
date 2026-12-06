// size: 2000x1300
// out: images/stage4/defense_in_depth/layers.png
// Reader gets: the agent's SQL passes four layers before the data, each stops something different, and the read-only role LEARN_READER is the one you rely on.
text("claude's SQL",150,60,40);
text('layer',230,125,38,'start',GREY);
text('stops',1290,125,38,'start',GREY);
highlight(210,385,470,70);                       // the layer that holds whatever the SQL says
const bands=[
  [150,'check_sql: an allowlist','allowed first words, one statement','your python',['writes, before they reach','snowflake, with a reason']],
  [350,'role LEARN_READER','secondary roles NONE; USAGE, SELECT on RAW','snowflake',['any write, drop or grant,','however the SQL is written']],
  [550,'warehouse LEARN_WH, LEARN_MONITOR','STATEMENT_TIMEOUT_IN_SECONDS = 30','snowflake',['long or expensive queries']],
  [750,"QUERY_TAG = 'learn-agent'",'stored with every statement','snowflake',['nothing: you find and','audit the queries later']],
];
bands.forEach(([y,name,sub,where,stops])=>{
  rect(60,y,1880,160);
  line(1250,y+10,1250,y+150,{strokeWidth:2.2});
  text(name,230,y+70,46,'start');
  text(sub,230,y+125,34,'start',GREY);
  text(where,1225,y+125,32,'end',GREY);
  lines(stops,1290,stops.length>1?y+68:y+92,38,50);
});
arrow([[150,85],[140,520],[150,985]],{strokeWidth:3.4});
cyl(40,980,460,270);
text('LEARN_SNOWFLAKE',270,1155,40);
text('.RAW tables',270,1205,36,'middle',GREY);
text('DELETE FROM RAW_ORDERS',330,62,38,'start');
arrow([[600,80],[680,185],[860,120],[930,80]],{stroke:BLUE,strokeWidth:3.4});
text('blocked: first word DELETE',950,80,36,'start',BLUE);
text('the snowflake layers hold even when your code is wrong',1200,1110,38,'middle',GREY);
signature();
