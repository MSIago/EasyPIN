board ARDUINO_UNO {
    pin LED 13 OUTPUT initial LOW;
    pin BUTTON 2 INPUT_PULLUP;

    pwm FAN 9 {
        frequency 490;
        resolution 8;
        initial 128;
    }

    uart DEBUG {
        tx 1;
        rx 0;
        baud 9600;
    }
}
