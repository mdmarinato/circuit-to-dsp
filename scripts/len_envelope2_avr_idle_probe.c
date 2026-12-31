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
static void report(struct avr_irq_t *irq,uint32_t v,void *param) {
    printf("%s,%llu,%u,%u\n",(const char *)param,
           (unsigned long long)mcu->cycle,v,mcu->data[0x25]);
}
static void adc(struct avr_irq_t *irq,uint32_t v,void *param) {
    for(int i=0;i<6;i++)
        avr_raise_irq(avr_io_getirq(mcu,AVR_IOCTL_ADC_GETIRQ,i),i==4?2400:500);
}
static void hook(avr_irq_t *irq,const char *name) {
    if(!irq){fprintf(stderr,"Missing irq %s\n",name);exit(2);}
    avr_irq_register_notify(irq,report,(void *)name);
}
int main(int argc,char **argv) {
    if(argc!=2)return 2;
    elf_firmware_t fw={0};
    if(elf_read_firmware(argv[1], &fw))return 2;
    mcu=avr_make_mcu_by_name("atmega328p");
    if(!mcu || avr_init(mcu))return 2;
    mcu->frequency=16000000; mcu->vcc=mcu->avcc=mcu->aref=5000;
    avr_load_firmware(mcu,&fw);
    avr_irq_t *timer=avr_get_interrupt_irq(mcu,11);
    if(!timer)return 2;
    hook(timer+AVR_INT_IRQ_PENDING,"pending");
    hook(timer+AVR_INT_IRQ_RUNNING,"running");
    hook(avr_io_getirq(mcu,AVR_IOCTL_SPI_GETIRQ(0),SPI_IRQ_OUTPUT),"spi");
    hook(avr_io_getirq(mcu,AVR_IOCTL_IOPORT_GETIRQ('B'),0),"ldac");
    hook(avr_io_getirq(mcu,AVR_IOCTL_IOPORT_GETIRQ('B'),2),"cs");
    avr_irq_t *trigger=avr_io_getirq(mcu,AVR_IOCTL_ADC_GETIRQ,ADC_IRQ_OUT_TRIGGER);
    if(!trigger)return 2;
    avr_irq_register_notify(trigger,adc,NULL);
    avr_ioport_external_t q={.name='D',.mask=(1<<2)|(1<<3)|(1<<4)|(1<<7),.value=(1<<4)|(1<<7)};
    avr_ioctl(mcu,AVR_IOCTL_IOPORT_SET_EXTERNAL('D'),&q);
    for(int i=2;i<=7;i++)if(q.mask&(1<<i))avr_raise_irq(avr_io_getirq(mcu,AVR_IOCTL_IOPORT_GETIRQ('D'),i),(q.value>>i)&1);
    while(mcu->cycle<1600000) {
        int state=avr_run(mcu);
        if(state==cpu_Crashed||state==cpu_Done)return 3;
    }
    printf("registers,%llu,%u,%u,%u,%u,%u\n",(unsigned long long)mcu->cycle,
           mcu->data[0x4c],mcu->data[0x4d],mcu->data[0x80],mcu->data[0x81],
           mcu->data[0x88]|(mcu->data[0x89]<<8));
    avr_terminate(mcu);
    return 0;
}
