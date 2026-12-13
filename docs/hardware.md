# Pico 2 WH to ILI9341 (SPI0)

| Pico GPIO | ILI9341 signal |
| --- | --- |
| GP18 | SCK |
| GP19 | MOSI |
| GP16 | MISO |
| GP17 | CS |
| GP20 | DC |
| GP21 | RESET |

Use a common ground. Verify the power and backlight requirements of your exact TFT module before wiring it. The code targets a 320 × 240 landscape display at rotation 270.
