// size: 2000x1250
// out: images/stage8/capstone_brief/join_case.png
// Reader gets: the join case is the one whose answer no single-table count gives: COUNT(*) after the join counts payments (39) and only COUNT(DISTINCT O.ID) counts the 37 orders, while the single-table counts are 55 and 51.
text('How many completed orders were paid by credit card?',1000,80,46);
rect(40,150,660,330);
text('RAW_ORDERS',370,215,46);
text('ID  USER_ID  ORDER_DATE  STATUS',370,270,34,'middle',GREY);
text('STATUS = completed',370,360,42);
text('67 of 99 orders',370,425,36,'middle',GREY);
rect(1260,150,700,330);
text('RAW_PAYMENTS',1610,215,46);
text('ORDER_ID  PAYMENT_METHOD  AMOUNT',1610,270,34,'middle',GREY);
text('PAYMENT_METHOD = credit_card',1610,360,36);
text('55 of 113 payments',1610,425,36,'middle',GREY);
arrow([[702,315],[750,312],[798,320]],{strokeWidth:3});
arrow([[1258,315],[1230,312],[1202,320]],{strokeWidth:3});
ell(1000,320,400,170);
text('JOIN',1000,315,46);
text('P.ORDER_ID = O.ID',1000,365,34,'middle',GREY);
arrow([[1000,406],[1010,520],[1000,628]],{strokeWidth:3});

rect(460,630,1080,310);
text('after the join',1000,690,38,'middle',GREY);
text('COUNT(*)',500,790,44,'start');
text('39',1010,790,52,'start');
text('counts payments',1120,788,34,'start',GREY);
highlight(490,830,1030,80);                        // the number the case expects
text('COUNT(DISTINCT O.ID)',500,885,44,'start');
text('37',1010,885,52,'start');
text('counts orders',1120,883,34,'start',GREY);

rect(40,1000,1920,170);
text('single-table counts on RAW_PAYMENTS: 55 credit card payments, 51 orders with a card payment',1000,1070,36);
text('neither is the answer, so a case like this catches an agent that skips the join',1000,1130,36,'middle',GREY);
signature();
