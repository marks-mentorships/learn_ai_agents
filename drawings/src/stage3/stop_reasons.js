// size: 2000x1250
// out: images/stage3/agent_loop_lesson/stop_reasons.png
// Reader gets: only stop_reason tool_use goes round the loop again; end_turn, max_tokens and running out of turns (max_turns) all leave the loop and return.
ell(900,230,460,170);
text('call claude',900,225,50);
text('turn 1, 2, 3 ...',900,275,36,'middle',GREY);
arrow([[900,318],[920,430],[900,535]],{strokeWidth:3});
ell(900,620,460,170);
text('stop_reason?',900,635,50);
highlight(400,690,230,70);                       // the only reason that loops
arrow([[670,640],[480,640],[400,565]],{strokeWidth:3});
text('tool_use',515,740,44);
rect(120,360,440,200);
text('run every tool',340,440,44);
text('append the results',340,500,36,'middle',GREY);
arrow([[340,358],[420,230],[668,230]],{strokeWidth:3});
text('next turn',430,190,40);
arrow([[240,562],[230,730],[240,895]],{strokeWidth:3});
text('turn = max_turns',275,830,40,'start');
rect(80,900,520,160);
text('return',340,965,44);
text('stop: "max_turns"',340,1025,38);
rect(1420,320,520,160);
text('return the answer',1680,385,44);
text('stop: "end_turn"',1680,445,38);
arrow([[1130,590],[1270,470],[1415,410]],{stroke:BLUE,strokeWidth:3.4});
text('end_turn',1240,430,42,'end',BLUE);
rect(1420,700,520,160);
text('return, cut off',1680,765,44);
text('stop: "max_tokens"',1680,825,38);
arrow([[1120,670],[1270,760],[1415,780]],{strokeWidth:3});
text('max_tokens',1250,860,42);
text('refusal, stop_sequence: return the reason too',1600,960,34,'middle',GREY);
signature();
