// size: 2000x1100
// out: images/stage1/messages_api/request_response.png
// Reader gets: you send model, max_tokens and a list of messages; Claude sends back one message whose content is a list of blocks, with stop_reason and usage.
let ty=frame(60,120,840,780,'editor','request');
lines(['client.messages.create(','  model="claude-haiku-5-5",','  max_tokens=512,','  messages=[','    {"role": "user",','     "content": "Name one','      Snowflake warehouse','      size."}','  ],',')'],95,ty+75,36,60);
ty=frame(1100,120,840,780,'editor','reply');
highlight(1125,ty+30,520,330);                   // content is a list of blocks
lines(['content: [','  {type: "text",','   text: "X-Small"}',']','','stop_reason: "end_turn"','','usage: input_tokens,','       output_tokens'],1140,ty+90,38,64);
arrow([[910,500],[1000,470],[1090,500]],{stroke:BLUE,strokeWidth:3.4});
text('one call',1000,430,42,'middle',BLUE);
text('3 required arguments',480,980,42,'middle',GREY);
text('content is a list of blocks',1460,980,42,'middle',GREY);
signature();
