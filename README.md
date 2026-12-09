Welcome to the final project for ECE 2360

For files to go in the Esp32 CPU, add the integrated folder and use the ino file contained within there. 

For the FPGA GPU, use the EdgeMind.fs file contained within or build it using the GOWIN software.


The main folders used in the final submission for ECE 2360 include:

EdgeMind/esp32/integrated

and 

EdgeMind/fpga/

the integrated folder is combining both my original FPGA to Esp32 code alongside Ardi's code of the software for the Esp32 board.

The FPGA folder has all of my model training and their weights to be loaded onto the FPGA board and ran.

The model was quantized from a PyTorch model I made from 32float to Int8 which reduced it's total storage to a quarter of the original at the cost of speed.
