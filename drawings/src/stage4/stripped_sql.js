// size: 2000x1250
// out: images/stage4/sql_guard/stripped_sql.png
// Reader gets: check_sql removes comments and strings first, then judges what is left: words in a string pass, a DELETE behind a comment and a ->> pipe are blocked.
const P=24, X=230;
const mono=(s,x,y,size,color=INK)=>[...s].forEach((c,i)=>{if(c!==' ')text(c,x+i*P+P/2,y,size,'middle',color);});
const strike=(s,from,to,y)=>line(X+from*P,y-12,X+to*P,y-14,{stroke:GREY,strokeWidth:2.6});
text('the SQL',X,70,38,'start',GREY);
text('check_sql',1720,70,38,'middle',GREY);
const rows=[
  [130,"SELECT id, 'drop table x' AS note FROM t -- DROP it",[[11,25],[41,51]],null,['allowed','no blocked word left']],
  [500,'/* hi */ DELETE FROM t',[[0,8]],[9,15],['blocked','first word DELETE']],
  [850,'SHOW STAGES ->> REMOVE @s',[],[12,15],['blocked','->> runs a second','statement']],
];
rows.forEach(([y,sql,cut,mark,verdict])=>{
  text('sent',X-30,y+50,34,'end',GREY);
  text('left',X-30,y+170,34,'end',GREY);
  if(mark)highlight(X+mark[0]*P-8,y+125,(mark[1]-mark[0])*P+16,65);
  mono(sql,X,y+50,40);
  cut.forEach(([a,b])=>strike(sql,a,b,y+50));
  let left=[...sql]; cut.forEach(([a,b])=>{for(let i=a;i<b;i++)left[i]=' ';});
  mono(left.join(''),X,y+170,40);
  arrow([[X+sql.length*P/2,y+72],[X+sql.length*P/2+12,y+100],[X+sql.length*P/2,y+128]],{strokeWidth:2.4});
  rect(1500,y+20,440,verdict.length>2?240:190);
  text(verdict[0],1720,y+90,46);
  lines(verdict.slice(1),1720,y+145,36,46,'middle',GREY);
});
arrow([[860,390],[770,385],[700,322]],{stroke:BLUE,strokeWidth:3.2});
text('a string and a comment, removed first',880,400,36,'start',BLUE);
signature();
