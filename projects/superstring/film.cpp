#include "optics.h"
#include "pants.h"
#include "quintic.h"
#include "second.h"
namespace graphics{
struct Matte{
 double a,b,fade;int x,y,w,h;
 std::vector<unsigned char>mask;
 void blit(double t){
 if(t<a||t>=b)return;
 int u=round(255*film::ease(0,fade,std::min(t-a,b-t)));
 for(int j=0;j<h;j++)for(int i=0;i<w;i++){
 auto s=&mask[(j*w+i)*4];if(s[3]==0)continue;
 auto d=&light::bytes[((j+y)*light::W+i+x)*3];
 int k=s[3]*u/255;
 for(int l=0;l<3;l++)d[l]=(d[l]*(255-k)+s[l]*k+127)/255;
 }}
};
std::vector<Matte> art;
void load(){
 std::ifstream f("build/cues.txt");Matte m;std::string p;
 while(f>>m.a>>m.b>>m.fade>>m.x>>m.y>>m.w>>m.h>>p){
 std::ifstream q(p,std::ios::binary);m.mask.resize(m.w*m.h*4);q.read((char*)m.mask.data(),m.mask.size());
 assert(q&&m.x>=0&&m.y>=0&&m.x+m.w<=light::W&&m.y+m.h<=light::H);art.push_back(m);}
}
void draw(double t){
 light::clear();
 if(t<40)film::prologue(t);
 else if(t<90)film::basics(t);
 else if(t<150)film::chiral(t);
 else if(t<200)film::sheet(t);
 else if(t<250)pants(t-200);
 else if(t>=420&&t<500)quintic(t-420);
 else film::second(t);
 double a=1;
 for(int k:{0,10,20,40,60,75,90,110,130,150,166,182,200,250,270,285,300,320,340,360,380,400,420,500,520,536,550,570,590,600})
 a*=film::ease(0,k==600?2:.52,std::abs(t-k));
 light::finish(a*a);
 for(auto &m:art)m.blit(t);
}
}
int main(int argc,char**argv){
 light::init();graphics::load();
 if(argc>=2 && std::string(argv[1])=="still"){
 for(int i=2;i<argc;i++){graphics::draw(atof(argv[i]));light::dump(("build/"+std::string(argv[i])+".ppm").c_str());}return 0;}
 if(argc!=3||graphics::art.empty())return 1;
 int i=atoi(argv[1])*24,end=atoi(argv[2])*24;
 for(;i<end;i++){
 graphics::draw(i/24.);
 if(fwrite(light::bytes,1,sizeof(light::bytes),stdout)!=sizeof(light::bytes))return 2;}
}
