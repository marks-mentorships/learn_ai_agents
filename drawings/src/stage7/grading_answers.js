// size: 2000x1250
// out: images/stage7/grading_answers/three_graders.png
// Reader gets: exact match fails a correct answer on wording, checking the fact (what grade does) finds the number and compares it within 1%, and an LLM judge is a second call for answers with no single number.
rect(40,60,900,130);
text('answer: "I found 99 orders."',490,142,40);
rect(1060,60,900,130);
text('expected: 99',1510,142,44);
text('three ways to decide if the answer is right',1000,270,40,'middle',GREY);

const cols=[
 [40,'exact match','answer equals expected',['expected == answer'],'False: wording differs',['fast, free, too strict:','"99" and "There are 99"','are both right']],
 [700,'check the fact','find the number, compare',['numbers found: 99','within 1% of 99? yes'],'passed: True',['"found 99, expected 99"','1% of 99 is 0.99, so','98 and 100 fail']],
 [1360,'LLM-as-judge','a second model call',['reads question, expected','and answer: PASS or FAIL'],'pass or fail + a reason',['for summaries and tone','one more call per case','shown here, not run']],
];
highlight(715,320,570,130);                        // what grade() does
cols.forEach(([x,title,sub,code,result,notes],i)=>{
  rect(x,310,600,790);
  text(title,x+300,385,46);
  text(sub,x+300,440,34,'middle',GREY);
  line(x+30,480,x+570,480,{strokeWidth:2});
  lines(code,x+300,555,36,54,'middle');
  arrow([[x+300,640],[x+310,670],[x+300,700]],{strokeWidth:3});
  text(result,x+300,770,40);
  line(x+30,830,x+570,830,{strokeWidth:2});
  lines(notes,x+300,895,34,52,'middle',GREY);
});
text('the fact grader is fooled if the right number sits in the wrong sentence',1000,1165,36,'middle',GREY);
signature();
