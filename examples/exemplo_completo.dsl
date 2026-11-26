board ESP32 {
    pin STATUS_LED 2 OUTPUT initial LOW;
    pin START_BUTTON 4 INPUT_PULLUP;
    pin LIMIT_SENSOR 34 INPUT;

    pwm MOTOR_SPEED 25 {
        frequency 20000;
        resolution 10;
        initial 0;
    }

    i2c SENSOR_BUS {
        sda 21;
        scl 22;
        frequency 400000;
    }

    uart DEBUG_PORT {
        tx 17;
        rx 16;
        baud 115200;
    }
}
