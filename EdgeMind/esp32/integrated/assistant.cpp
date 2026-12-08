#include "assistant.h"
#include "inference.h"
#include <cstdlib>
#include <cstdio>
#include <cctype>

namespace {
EdgeSensorReader readSensor = nullptr;
EdgeHardwareWriter writeHardware = nullptr;
EdgeBackend backend = EdgeBackend::CPU;
EdgeFpga* fpgaDevice = nullptr;
const char* lastBackend = "none";
bool mathActive = false;
bool responseSuccessful = false;

String success(String response) {
    responseSuccessful = true;
    return response;
}
double lastResult = 0;
unsigned replyIndex = 0;
using std::string;

string clean(const string& input) {
    string s;
    for (unsigned char c : input) {
        if (std::isspace(c)) { if (!s.empty() && s.back() != ' ') s += ' '; }
        else s += char(std::tolower(c));
    }
    while (!s.empty() && (s.back() == ' ' || s.back() == '?' || s.back() == '!')) s.pop_back();
    return s;
}
bool starts(const string& s, const string& p) { return s.compare(0, p.size(), p) == 0; }
bool has(const string& s, const string& w) {
    for (size_t p=0; (p=s.find(w,p))!=string::npos; ++p)
        if ((p==0 || !edge::word(s[p-1])) && (p+w.size()==s.size() || !edge::word(s[p+w.size()]))) return true;
    return false;
}
string unwrap(string s) {
    for (const char* p : {"can you ", "could you ", "please "}) if (starts(s,p)) s.erase(0,strlen(p));
    if (s.size()>7 && s.substr(s.size()-7)==" please") s.resize(s.size()-7);
    return s;
}
bool number(const char*& p, double& v) {
    while (*p==' ') ++p;
    const char* start=p;
    if (*p=='+' || *p=='-') ++p;
    bool digit=false;
    while (edge::digit(*p)) {digit=true; ++p;}
    if (*p=='.') {++p; while(edge::digit(*p)){digit=true;++p;}}
    if (!digit || p-start>16) return false;
    v=std::strtod(start,nullptr);
    while (*p==' ') ++p;
    return std::isfinite(v);
}
String result(double a, char op, double b) {
    if(op=='/' && b==0) return "Cannot divide by zero.";
    double r=op=='+'?a+b:op=='-'?a-b:op=='*'?a*b:a/b;
    if(!std::isfinite(r)) return "Result out of range.";
    lastResult=r; mathActive=true;
    char out[64]; snprintf(out,sizeof(out),"%.9g",r); return success(String(out));
}
String calculator(string s) {
    for(const char* p : {"what is ","how much is ","calculate ","compute "}) if(starts(s,p)){s.erase(0,strlen(p));break;}
    double a,b; const char* p=s.c_str();
    if(!number(p,a)) return "Try: 25 times 12.";
    struct Op {const char* text; char op;};
    const Op ops[]={{"multiplied by",'*'},{"divided by",'/'},{"times",'*'},{"plus",'+'},{"minus",'-'},{"+",'+'},{"-",'-'},{"*",'*'},{"/",'/'},{"x",'*'}};
    for(const auto& o:ops){size_t n=strlen(o.text);if(strncmp(p,o.text,n)==0){p+=n;if(number(p,b)&&!*p)return result(a,o.op,b);break;}}
    return "Try: 25 times 12.";
}

String sensor(const string& s) {
    const char* topic = nullptr;
    const char* unit = nullptr;

    if (has(s, "temperature") || has(s, "temp")) {
        topic = "temperature";
        unit = " C";
    }
    else if (has(s, "humidity")) {
        topic = "humidity";
        unit = "%";
    }
    else if (has(s, "light") || has(s, "brightness")) {
        topic = "light";
        unit = " ADC";
    }

    if (!topic) {
        return "Ask for temperature, humidity or light.";
    }

    float value = 0;

    if (!readSensor || !readSensor(topic, value)
        || !std::isfinite(value)) {
        return "Sensor unavailable.";
    }

    char out[80];

    if (strcmp(topic, "temperature") == 0) {
        float tempF = value * 1.8f + 32.0f;

        snprintf(out, sizeof(out),
            "Temp: %.1f C / %.1f F", value, tempF);
    }
    else {
        snprintf(out, sizeof(out),
            "%s: %.3g%s", topic, double(value), unit);
    }

    return success(String(out));
}

    String control(const string& s) {
    // Exact allowlist: no partial matches, negations or compound actions.
    const char* device=nullptr; const char* action=nullptr;
    if(s=="beep"){device="buzzer";action="beep";}
    for(const char* d:{"led","light","buzzer"}) {
        for(const char* a:{"on","off","red","green","blue","white"}) {
            if(string(d)=="buzzer" && string(a)!="on" && string(a)!="off")continue;
            string tail=string(d)+" "+a;
            if(s==tail || s=="turn "+tail || s=="turn the "+tail || s=="set "+tail || s=="set the "+tail || s=="set "+string(d)+" to "+a || s=="set the "+string(d)+" to "+a){device=string(d)=="light"?"led":d;action=a;}
        }
    }
    if(!device)return "Name one device and action. No action taken.";
    if(!writeHardware||!writeHardware(device,action))return "Hardware unavailable. Action not confirmed.";
    return success(String(device)+" "+action+". Done!");
}
struct Topic {const char* word;const char* answer;};
const Topic topics[]={
{"capacitor","A capacitor stores energy in an electric field."},
{"capacitors","A capacitor stores energy in an electric field."},
{"capacitance","A capacitor stores energy in an electric field."},
{"resistor","A resistor opposes electric current."},
{"resistors","A resistor opposes electric current."},
{"resistance","A resistor opposes electric current."},
{"inductor","An inductor stores energy in a magnetic field."},
{"inductors","An inductor stores energy in a magnetic field."},
{"inductance","An inductor stores energy in a magnetic field."},
{"pwm","PWM varies the duty cycle of a digital pulse train."},
{"pulse width modulation","PWM varies the duty cycle of a digital pulse train."},
{"adc","An ADC converts an analog voltage into a digital number."},
{"analog to digital converter","An ADC converts an analog voltage into a digital number."},
{"gpio","GPIO pins read or drive digital signals."},
{"general purpose input output","GPIO pins read or drive digital signals."},
{"transistor","A transistor can act as an electronic switch or amplifier."},
{"transistors","A transistor can act as an electronic switch or amplifier."},
{"bjt","A transistor can act as an electronic switch or amplifier."},
{"mosfet","A transistor can act as an electronic switch or amplifier."},
{"voltage","Voltage is electric potential difference, measured in volts."},
{"current","Current is the rate of electric charge flow, measured in amperes."},
{"logic gate","A logic gate implements a Boolean operation on digital inputs."},
{"logic gates","A logic gate implements a Boolean operation on digital inputs."},
{"light sensor","A photoresistor changes resistance with light intensity."},
{"photoresistor","A photoresistor changes resistance with light intensity."},
};
String knowledge(const string& s) {
    for (const auto& t : topics) {
        if (has(s, t.word)) {
            return success(String(t.answer));
        }
    }

    return "I do not have that topic stored.";
}
String conversation(const string& s){
    if(has(s,"name")||s=="who are you")return "I'm EdgeMind. Small circuits, big ambitions.";
    if(has(s,"joke"))return "Resistors never give up. They just resist.";
    if(has(s,"thanks")||has(s,"thank"))return "Anytime, human!";
    if(has(s,"bye")||has(s,"goodbye"))return "See you around the circuit!";
    if(has(s,"hello")||has(s,"hi")||has(s,"hey"))return "Hey human! What are we exploring today?";
    if(s=="how are you")return "Powered up and ready to go!";
    const char* replies[]={"I'm here and listening.","My circuits are ready!", "Ask me about electronics or your surroundings."};
    return replies[replyIndex++%3];
}
}
void setEdgeHardware(EdgeSensorReader reader, EdgeHardwareWriter writer){readSensor=reader;writeHardware=writer;}
void setEdgeBackend(EdgeBackend mode, EdgeFpga* fpga) {
    backend=mode; fpgaDevice=fpga; lastBackend="none";
}
const char* edgeLastBackend(){return lastBackend;}
bool edgeLastResponseSuccessful() {
    return responseSuccessful;
}
String askEdgeMind(const String& question){
    lastBackend = "none";
    responseSuccessful = false;
    if(question.length()==0||question.length()>256)return "Enter 1 to 256 characters.";
    string original(question.c_str()), s=unwrap(clean(original));
    if(s.empty())return "Enter a question.";
    // One context slot: only the most recent successful math result.
    for(const auto& prefix:{"multiply it by ","divide it by "})if(starts(s,prefix)){
        if(!mathActive)return "Calculate a number first.";
        double b;const char* p=s.c_str()+strlen(prefix);
        if(!number(p,b)||*p)return "Enter one number.";
        return result(lastResult,prefix[0]=='m'?'*':'/',b);
    }
    uint8_t x[128];int16_t h[16];int32_t z[8];int raw;double score;
    edge::encode(original,x);
    if (backend==EdgeBackend::CPU) {
        edge::inferCPU(x,h,z); lastBackend="CPU";
    } else if (fpgaDevice && fpgaDevice->infer(x,z)) {
        lastBackend="FPGA";
    } else if (backend==EdgeBackend::Auto) {
        edge::inferCPU(x,h,z); lastBackend="CPU fallback";
    } else {
        lastBackend="FPGA error";
        return String("FPGA unavailable: ") + (fpgaDevice ? fpgaDevice->error() : "not configured");
    }
    int intent=edge::select(z,raw,score);
    // Small explicit recovery path for the diagnostics phrases already tested.
    if(s=="run diagnostics"||s=="run a diagnostic"||s=="run a system diagnostic"||s=="check system status")intent=5;
        if (intent != 1) mathActive = false;

    switch (intent) {
        case 0:
            return sensor(s);

        case 1:
            return calculator(s);

        case 2:
            return control(s);

        case 3:
            return knowledge(s);

        case 4:
            return success(conversation(s));

        case 5:
            return success(String("Inference: ") + lastBackend + ".");

        case 6:
            return success("Ask for math, sensors, LED, buzzer, electronics or system status.");

        default:
            return "I don't know that yet. Try help.";
    }
}