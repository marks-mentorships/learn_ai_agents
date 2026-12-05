// size: 2000x1200
// out: images/stage3/tool_errors/run_tool_paths.png
// Reader gets: run_tool turns every tool_use into a tool_result: a success carries the JSON, and a raised error or an unknown tool name comes back with is_error true instead of crashing the loop.
text('tool_use',350,70,40,'middle',GREY);
text('tool_result',1670,70,40,'middle',GREY);
const L=60, LW=580, R=1400, RW=540;
[[100,'works',['name: "run_sql"','input: {"sql": "SELECT ..."}']],
 [400,'wrong input key',['name: "run_sql"','input: {"query": "SELECT ..."}']],
 [700,'unknown tool',['name: "list_tables"','input: {}']]].forEach(([y,head,ls])=>{
  rect(L,y,LW,190); text(head,L+30,y+55,36,'start',GREY); lines(ls,L+30,y+110,34,52);
});
highlight(R+15,490,RW-30,55);                    // an error is still a result
highlight(R+15,913,RW-30,55);
rect(R,100,RW,190); lines(['content: \'{"columns":','  ["N"], "rows": [[99]]}\''],R+30,170,34,56);
rect(R,400,RW,180); lines(['content: "KeyError: \'sql\'"','is_error: true'],R+30,475,34,52);
rect(R,680,RW,340); lines(['content: "Unknown tool','  \'list_tables\'. Available','  tools: run_sql,','  describe_table."','is_error: true'],R+30,745,34,52);
rect(760,400,500,240);
text('run_tool',1010,475,52);
text('try: run the tool',1010,540,36);
text('except: error result',1010,595,36);
arrow([[640,195],[700,300],[780,395]],{strokeWidth:2.6});
arrow([[640,495],[700,505],[756,510]],{strokeWidth:2.6});
arrow([[640,795],[700,700],[780,645]],{strokeWidth:2.6});
arrow([[1240,395],[1320,280],[1396,200]],{strokeWidth:2.6});
arrow([[1262,510],[1330,500],[1396,500]],{strokeWidth:2.6});
arrow([[1240,645],[1320,760],[1396,840]],{stroke:BLUE,strokeWidth:3.4});
text('always a tool_result, never an exception',1000,1110,40,'middle',GREY);
signature();
