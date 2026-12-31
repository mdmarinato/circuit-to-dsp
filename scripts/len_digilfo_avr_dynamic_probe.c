#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include "sim_avr.h"
#include "sim_elf.h"
#include "avr_spi.h"
#include "avr_adc.h"
#include "avr_ioport.h"
#include "sim_interrupts.h"

static avr_t *mcu;
static int scenario, active, cv_ext=500, cv_knob=1000;
static uint32_t u32(unsigned p) {
    return (uint32_t)mcu->data[p]|((uint32_t)mcu->data[p+1]<<8)|((uint32_t)mcu->data[p+2]<<16)|((uint32_t)mcu->data[p+3]<<24);
}
static unsigned u16(unsigned p) {return mcu->data[p]|(mcu->data[p+1]<<8);}
static void report(struct avr_irq_t *irq,uint32_t v,void *param) {
    const char *s=param;
    if(s[0]=='r'){
        active=v!=0;
        printf("ram,%llu,%u,%u,%u,%u,%u,%u,%u\n",(unsigned long long)mcu->cycle,v,
               u32(0x1e8),u32(0x1e4),mcu->data[0x102],u16(0x1e2),u16(0x100),u32(0x198));
    }
    printf("%s,%llu,%u,%u\n",s,(unsigned long long)mcu->cycle,v,mcu->data[0x25]);
}
static void adc(struct avr_irq_t *irq,uint32_t v,void *param) {
    union {avr_adc_mux_t mux;uint32_t value;} e={.value=v};
    if(e.mux.kind!=ADC_MUX_SINGLE || e.mux.src>5)exit(4);
    int mv=e.mux.src==0?cv_ext:(e.mux.src==1?cv_knob:0);
    avr_raise_irq(avr_io_getirq(mcu,AVR_IOCTL_ADC_GETIRQ,e.mux.src),mv);
    printf("adc,%llu,%lu,%d\n",(unsigned long long)mcu->cycle,e.mux.src,mv);
}
static void adc_read(struct avr_irq_t *irq,uint32_t v,void *param) {
    printf("adc_read,%llu,%u,%u\n",(unsigned long long)mcu->cycle,mcu->data[0x7c]&15,u16(0x78));
}
static void hook(avr_irq_t *irq,const char *name) {
    if(!irq){fprintf(stderr,"Missing irq %s\n",name);exit(2);}
    avr_irq_register_notify(irq,report,(void*)name);
}
int main(int argc,char **argv) {
    if(argc!=2)return 2;
    unsigned long end=5200000;
    elf_firmware_t fw={0};if(elf_read_firmware(argv[1],&fw))return 2;
    mcu=avr_make_mcu_by_name("atmega328p");
    if(!mcu||avr_init(mcu))return 2;
    mcu->frequency=16000000;mcu->vcc=mcu->avcc=mcu->aref=5000;
    avr_load_firmware(mcu,&fw);
    avr_irq_t *timer=avr_get_interrupt_irq(mcu,11);if(!timer)return 2;
    hook(timer+AVR_INT_IRQ_PENDING,"pending");hook(timer+AVR_INT_IRQ_RUNNING,"running");
    hook(avr_io_getirq(mcu,AVR_IOCTL_SPI_GETIRQ(0),SPI_IRQ_OUTPUT),"spi");
    hook(avr_io_getirq(mcu,AVR_IOCTL_IOPORT_GETIRQ('B'),0),"ldac");
    hook(avr_io_getirq(mcu,AVR_IOCTL_IOPORT_GETIRQ('B'),1),"cs1");
    hook(avr_io_getirq(mcu,AVR_IOCTL_IOPORT_GETIRQ('B'),2),"cs2");
    avr_irq_t *trigger=avr_io_getirq(mcu,AVR_IOCTL_ADC_GETIRQ,ADC_IRQ_OUT_TRIGGER);if(!trigger)return 2;
    avr_irq_register_notify(trigger,adc,NULL);
    avr_irq_t *read_high=avr_iomem_getirq(mcu,0x79,"ADCH",AVR_IOMEM_IRQ_ALL);
    if(!read_high)return 2;avr_irq_register_notify(read_high,adc_read,NULL);
    avr_ioport_external_t q={.name='D',.mask=(1<<4)|(1<<5)|(1<<6),.value=(1<<5)|(1<<6)};
    avr_ioctl(mcu,AVR_IOCTL_IOPORT_SET_EXTERNAL('D'),&q);
    for(int i=4;i<=6;i++)avr_raise_irq(avr_io_getirq(mcu,AVR_IOCTL_IOPORT_GETIRQ('D'),i),(q.value>>i)&1);
    const unsigned long at[]={500000,1000000,1500000,2000000,2800000,3600000,4400000};
    const int ext[]={500,500,3500,1500,250,0,0},knob[]={1000,1000,4500,500,2500,0,0};
    const unsigned char pins[]={ (1<<4)|(1<<6), (1<<4), (1<<4), (1<<4)|(1<<5), (1<<5)|(1<<6), (1<<4)|(1<<6), (1<<5)|(1<<6) };
    int event=0;
    while(mcu->cycle<end||active){
        if(event<7&&mcu->cycle>=at[event]){
            cv_ext=ext[event];cv_knob=knob[event];q.value=pins[event];
            avr_ioctl(mcu,AVR_IOCTL_IOPORT_SET_EXTERNAL('D'),&q);
            for(int i=4;i<=6;i++)avr_raise_irq(avr_io_getirq(mcu,AVR_IOCTL_IOPORT_GETIRQ('D'),i),(q.value>>i)&1);
            printf("control_drive,%llu,%d,%d,%d,%u\n",(unsigned long long)mcu->cycle,event,cv_ext,cv_knob,q.value);
            event++;
        }
        if(mcu->cycle>end+4000)return 5;
        int state=avr_run(mcu);if(state==cpu_Crashed||state==cpu_Done)return 3;
    }
    printf("registers,%llu,%u,%u,%u,%u,%u\n",(unsigned long long)mcu->cycle,mcu->data[0x4c],mcu->data[0x4d],mcu->data[0x80],mcu->data[0x81],u16(0x88));
    avr_terminate(mcu);return 0;
}
