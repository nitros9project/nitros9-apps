#off1=0
#toff=0
# offset=0
	.text
	.global	restore
restore:
	ldd	(index),u
	bne	.l4
	ldd	#-1
	rts
.l4:
	ldd	(index),u
	subd	#1
	std	(index),u
	ldd	#6
	pshs	b,a
	ldd	(index),u
	lbsr	(__mulint16)
	leax	0+moves,u
	pshs	b,a;ga
	ldd	b,x
	std	(current_x),u
	ldd	0,s
	leax	2+moves,u
	puls	a,b
	ldd	b,x
	std	(current_y),u
	ldd	(index),u
	leas	2,s
.l1:
	rts
	.type	restore,@function
	.size	restore,$-restore
