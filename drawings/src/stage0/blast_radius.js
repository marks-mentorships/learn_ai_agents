// size: 2000x1150
// out: images/stage0/safety/blast_radius.png
// Reader gets: limit what an agent can touch (a dev target, a role that cannot write prod, an XSMALL warehouse and a limit) so a mistake stays small.
highlight(560,80,330,90);                        // the idea: a small blast radius
text('blast radius',720,140,60);
ell(720,620,1180,800,{strokeWidth:3.4});
rect(560,530,320,150); text('agent',720,625,58);
text('dev target',720,360,46);
text('XSMALL warehouse',470,830,42);
text('limit 100',990,830,42);
text('read-only role',720,950,42);
cyl(1500,330,400,320);
text('prod',1700,520,60);
line(1390,330,1400,700,{stroke:BLUE,strokeWidth:6});
arrow([[880,600],[1100,560],[1370,540]],{strokeWidth:3});
text('no write grant',1400,780,44,'middle',BLUE);
text('keys in .env,',1700,880,40,'middle',GREY);
text('never in chat',1700,940,40,'middle',GREY);
signature();
