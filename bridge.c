#define _XOPEN_SOURCE_EXTENDED 1
#include <ncursesw/curses.h>
#include <sqlite3.h>
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <locale.h>
#include <time.h>
#include <unistd.h>
typedef int64_t I;
static sqlite3 *db;
static sqlite3_stmt *frame,*field;
static I mx, my;
static char hostname[128];

static sqlite3_stmt *prepare(const char *sql) {
    sqlite3_stmt *s=NULL;
    if(sqlite3_prepare_v2(db,sql,-1,&s,NULL)!=SQLITE_OK) {
        if(stdscr) endwin();
        fprintf(stderr,"Pulse: %s\n",sqlite3_errmsg(db));
        exit(1);
    }
    return s;
}
I pulse_open(void) {
    char path[4096];
    const char *dir=getenv("PULSE_DIR");
    if(!dir || !isatty(0) || !isatty(1)) {
        fprintf(stderr,"Run pulse in a terminal or use pulse snapshot\n"); return 0;
    }
    snprintf(path,sizeof path,"%s/pulse.db",dir);
    if(sqlite3_open_v2(path,&db,SQLITE_OPEN_READONLY,NULL)!=SQLITE_OK) {
        fprintf(stderr,"No history. Start pulse.service first.\n"); return 0;
    }
    sqlite3_busy_timeout(db,300);
    frame=prepare("SELECT data,event FROM frames WHERE id=?");
    field=prepare("SELECT json_extract(?1,?2),json_array_length(?1,?2)");
    gethostname(hostname,sizeof hostname-1);
    setlocale(LC_ALL,"");
    initscr(); cbreak(); noecho(); keypad(stdscr,TRUE); curs_set(0);
    timeout(400); set_escdelay(30);
    mousemask(BUTTON1_CLICKED|BUTTON4_PRESSED|BUTTON5_PRESSED,NULL);
    if(has_colors()){
        start_color(); use_default_colors();
        int palette[]={0,255,75,221,205,110,80,235,231};
        int basic[]={0,7,6,3,5,7,2,0,7};
        for(int i=1;i<=8;i++)
            init_pair(i,COLORS>=256?palette[i]:basic[i],COLORS>=256?(i>=7?67:234):(i>=7?6:-1));
        bkgd(' '|COLOR_PAIR(1));
    }
    return 1;
}
void pulse_close(void) {
    endwin(); sqlite3_finalize(field); sqlite3_finalize(frame); sqlite3_close(db);
}
int64_t pulse_width(void) { return COLS; }
I pulse_height(void){return LINES;}
I pulse_x(void){return mx;}
I pulse_y(void){return my;}
I pulse_key(void){
    refresh();
    int k=getch();
    switch(k){
        case KEY_MOUSE: {
            MEVENT e;
            if(getmouse(&e)!=OK) return -1;
            mx=e.x;my=e.y;
            if(e.bstate&BUTTON4_PRESSED)return 1003;
            if(e.bstate&BUTTON5_PRESSED)return 1004;
            return 1005;
        }
        case KEY_LEFT:return 1001;
        case KEY_RIGHT:return 1002;
        case KEY_UP:return 1003;
        case KEY_DOWN:return 1004;
        case KEY_ENTER:return 10;
        default:return k;
    }
}
void pulse_put(I y,I x,I color,const char *s,size_t n){
    if(y<0||x<0||y>=LINES||x>=COLS||n>8192)return;
    attrset(COLOR_PAIR(color)|((color==3||color==4||color==8)?A_BOLD:0));
    mvaddnstr(y,x,s,(int)n);
}
// Drop the old SELECT before waiting for input so replay never pins the WAL.
I pulse_load(I cursor){
    erase();
    sqlite3_reset(field);sqlite3_clear_bindings(field);sqlite3_reset(frame);
    I id=cursor;
    sqlite3_bind_int64(frame,1,id);
    if(sqlite3_step(frame)!=SQLITE_ROW)return 0;
    sqlite3_bind_text(field,1,(const char*)sqlite3_column_text(frame,0),-1,SQLITE_TRANSIENT);
    sqlite3_reset(frame);
    return id;
}
I pulse_query(I kind,I id){
    const char *queries[]={
        "SELECT min(id) FROM frames","SELECT max(id) FROM frames",
        "SELECT max(id) FROM frames WHERE id<? AND event!=''",
        "SELECT min(id) FROM frames WHERE id>? AND event!=''",
        "SELECT stamp FROM frames WHERE id=?",
        "SELECT cpu FROM frames WHERE id=?",
        "SELECT mem FROM frames WHERE id=?"};
    sqlite3_stmt *s=prepare(queries[kind]);
    if(kind>=2)sqlite3_bind_int64(s,1,id);
    I val=sqlite3_step(s)==SQLITE_ROW?sqlite3_column_int64(s,0):0;
    sqlite3_finalize(s);return val;
}
I pulse_now(void){return time(NULL);}
static const char *lookup(const char *key,size_t n){
    sqlite3_reset(field);
    sqlite3_bind_text(field,2,key,(int)n,SQLITE_TRANSIENT);
    if(sqlite3_step(field)!=SQLITE_ROW||sqlite3_column_type(field,0)==SQLITE_NULL)return NULL;
    return (const char*)sqlite3_column_text(field,0);
}
I pulse_value(const char *key,size_t n,I length){
    if(!lookup(key,n))return -1;
    return sqlite3_column_int64(field,length?1:0);
}
void pulse_label(I y,I x,I color,I width,const char *key,size_t n){
    const char *v=n==0?hostname:lookup(key,n);
    if(!v)v="--";
    size_t len=strlen(v);
    if(width>0 && len>(size_t)width)len=width;
    pulse_put(y,x,color,v,len);
}
void pulse_clock(I y,I x,I stamp,I color){
    time_t t=stamp;char buf[32];
    strftime(buf,sizeof buf,"%H:%M:%S",localtime(&t));
    pulse_put(y,x,color,buf,8);
}
void pulse_events(I y,I rows,I id,I width){
    sqlite3_stmt *s=prepare("SELECT stamp,event FROM frames WHERE id<=? AND event!='' ORDER BY id DESC LIMIT ?");
    sqlite3_bind_int64(s,1,id);sqlite3_bind_int64(s,2,rows);
    int seen=0;
    while(sqlite3_step(s)==SQLITE_ROW){
        seen++;
        pulse_clock(y,3,sqlite3_column_int64(s,0),5);
        const char *text=(const char*)sqlite3_column_text(s,1);
        pulse_put(y++,14,3,text,strnlen(text,width-15));
    }
    if(!seen)pulse_put(y,3,5,"No threshold crossings",22);
    sqlite3_finalize(s);
}
// Peak per bucket, oldest to newest. A missing GPU reading is never zero.
I pulse_graph(I y,I x,I w,I col,I id,I span,I color,I height){
    sqlite3_stmt *s=prepare("SELECT id,cpu,mem,gpu FROM frames WHERE id>? AND id<=? ORDER BY id");
    sqlite3_bind_int64(s,1,id-span);sqlite3_bind_int64(s,2,id);
    int levels[512];
    if(w<1||w>512){sqlite3_finalize(s);return 0;}
    for(int i=0;i<w;i++)levels[i]=-1;
    I first=0;
    while(sqlite3_step(s)==SQLITE_ROW){
        I seq=sqlite3_column_int64(s,0);
        if(!first)first=seq;
        I i=(seq-id+span-1)*w/span;
        int val=sqlite3_column_int(s,col);
        if(i>=0 && i<w && val>levels[i])levels[i]=val;
    }
    sqlite3_finalize(s);
    const char *glyphs[]={" ","▁","▂","▃","▄","▅","▆","▇","█"};
    for(int i=0;i<w;i++){
        int v=levels[i];
        I units=v>0?(v*height*8+99)/100:0;
        for(I r=0;r<height;r++){
            I part=units-8*r;
            if(part<=0 && r>0)break;
            const char *g=v<0?"·":v==0?"─":glyphs[part>8?8:part];
            I ink=v<0?5:v>=95?4:v>=80?3:color;
            pulse_put(y+height-1-r,x+i,ink,g,strlen(g));
        }
    }
    return first;
}
