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
static int wrong_mux;
static void snapshot(const char *name) {
    printf("%s,%llu",name,(unsigned long long)mcu->cycle);
    for(int ch=0;ch<2;ch++) {
        unsigned base=ch?0x250:0x270;
        for(int i=0;i<26;i++)printf(",%u",mcu->data[base+i]);
    }
    printf("\n");
}
static void report(struct avr_irq_t *irq,uint32_t v,void *param) {
    if (((const char*)param)[0]=='r')snapshot(v?"entry_ram":"exit_ram");
    printf("%s,%llu,%u,%u\n",(const char *)param,
           (unsigned long long)mcu->cycle,v,mcu->data[0x25]);
}
static void gate_report(struct avr_irq_t *irq,uint32_t v,void *param) {
    int ch=(int)(intptr_t)param;
    printf("gate_isr,%llu,%d,%u,%u\n",(unsigned long long)mcu->cycle,ch,v,(mcu->data[0x29]>>(2+ch))&1);
}
static void adc(struct avr_irq_t *irq,uint32_t v,void *param) {
    union { avr_adc_mux_t mux; uint32_t value; } e = {.value=v};
    if(e.mux.kind != ADC_MUX_SINGLE || e.mux.src>5)exit(4);
    int sel=(mcu->data[0x25]>>1)&1;
    const int fixed[]={75,125,150,175};
    int mv=e.mux.src<4 ? fixed[e.mux.src] :
        (e.mux.src==4 ? (mcu->cycle<2200000 ? ((sel^wrong_mux)?3500:750) : ((sel^wrong_mux)?1500:3000)) : ((sel^wrong_mux)?100:50));
    avr_raise_irq(avr_io_getirq(mcu,AVR_IOCTL_ADC_GETIRQ,e.mux.src),mv);
    printf("adc_trigger,%llu,%lu,%d,%d\n",(unsigned long long)mcu->cycle,e.mux.src,sel,mv);
}
static void adc_read(struct avr_irq_t *irq,uint32_t v,void *param) {
    printf("adc_register,%llu,%u,%u,%u\n",(unsigned long long)mcu->cycle,mcu->data[0x7c]&15,
           (mcu->data[0x25]>>1)&1,mcu->data[0x78]|(mcu->data[0x79]<<8));
}
static void hook(avr_irq_t *irq,const char *name) {
    if(!irq){fprintf(stderr,"Missing irq %s\n",name);exit(2);}
    avr_irq_register_notify(irq,report,(void *)name);
}
int main(int argc,char **argv) {
    if(argc!=3)return 2;
    wrong_mux=atoi(argv[2]); if(wrong_mux!=0&&wrong_mux!=1)return 2;
    elf_firmware_t fw={0};
    if(elf_read_firmware(argv[1], &fw))return 2;
    mcu=avr_make_mcu_by_name("atmega328p");
    if(!mcu || avr_init(mcu))return 2;
    mcu->frequency=16000000; mcu->vcc=mcu->avcc=mcu->aref=5000;
    avr_load_firmware(mcu,&fw);




    avr_irq_t *timer=avr_get_interrupt_irq(mcu,11);
    avr_irq_t *gate1=avr_get_interrupt_irq(mcu,1);
    avr_irq_t *gate2=avr_get_interrupt_irq(mcu,2);
    if(!timer||!gate1||!gate2)return 2;
    hook(timer+AVR_INT_IRQ_RUNNING,"running");
    hook(avr_io_getirq(mcu,AVR_IOCTL_SPI_GETIRQ(0),SPI_IRQ_OUTPUT),"spi");
    hook(avr_io_getirq(mcu,AVR_IOCTL_IOPORT_GETIRQ('B'),0),"ldac");
    hook(avr_io_getirq(mcu,AVR_IOCTL_IOPORT_GETIRQ('B'),2),"cs");
    hook(avr_io_getirq(mcu,AVR_IOCTL_IOPORT_GETIRQ('B'),1),"mux");
    avr_irq_register_notify(gate1+AVR_INT_IRQ_RUNNING,gate_report,(void*)(intptr_t)0);
    avr_irq_register_notify(gate2+AVR_INT_IRQ_RUNNING,gate_report,(void*)(intptr_t)1);
    avr_irq_t *trigger=avr_io_getirq(mcu,AVR_IOCTL_ADC_GETIRQ,ADC_IRQ_OUT_TRIGGER);
    if(!trigger)return 2;
    avr_irq_register_notify(trigger,adc,NULL);
    avr_irq_t *read_high=avr_iomem_getirq(mcu,0x79,"ADCH",AVR_IOMEM_IRQ_ALL);
    if(!read_high)return 2;
    avr_irq_register_notify(read_high,adc_read,NULL);
    avr_ioport_external_t q={.name='D',.mask=(1<<2)|(1<<3)|(1<<4)|(1<<7),.value=(1<<7)};
    avr_ioctl(mcu,AVR_IOCTL_IOPORT_SET_EXTERNAL('D'),&q);
    for(int i=2;i<=7;i++)if(q.mask&(1<<i))avr_raise_irq(avr_io_getirq(mcu,AVR_IOCTL_IOPORT_GETIRQ('D'),i),(q.value>>i)&1);
    const unsigned long times[]={2000459,2010850,2800450,2840410,3000450,3200450};
    const int chans[]={0,1,0,1,0,0};
    const int levels[]={1,1,0,0,1,0};
    int event=0;
    while(mcu->cycle<4000000) {
        if(event<6&&mcu->cycle>=times[event]) {
            int pin=2+chans[event];
            if(levels[event])q.value|=1<<pin; else q.value&=~(1<<pin);
            avr_ioctl(mcu,AVR_IOCTL_IOPORT_SET_EXTERNAL('D'),&q);
            printf("gate_drive,%llu,%d,%d\n",(unsigned long long)mcu->cycle,chans[event],levels[event]);
            avr_raise_irq(avr_io_getirq(mcu,AVR_IOCTL_IOPORT_GETIRQ('D'),pin),levels[event]);
            event++;
        }
        int state=avr_run(mcu);
        if(state==cpu_Crashed||state==cpu_Done)return 3;
    }
    for(int ch=0;ch<2;ch++) {
        const unsigned base=ch?0x250:0x270;
        printf("ram,%d",ch);
        for(int i=0;i<32;i++)printf(",%u",mcu->data[base+i]);
        printf("\n");
    }
    printf("registers,%llu,%u,%u,%u,%u,%u\n",(unsigned long long)mcu->cycle,
           mcu->data[0x4c],mcu->data[0x4d],mcu->data[0x80],mcu->data[0x81],
           mcu->data[0x88]|(mcu->data[0x89]<<8));
    avr_terminate(mcu);
    return 0;
}
