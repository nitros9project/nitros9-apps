struct step { int x, y, direction; };
extern struct step moves[936];
extern unsigned index;
extern unsigned current_x, current_y;
int restore(void)
{
    if (!index) return -1;
    --index;
    current_x = moves[index].x;
    current_y = moves[index].y;
    return index;
}
