from math import pi, sqrt
import matplotlib.pyplot as plt
C = 100e-9
R = 1 / (2*pi*1000*C)
Rs = 1600
fc = 1 / (2*pi*Rs*C)
print('need R =', round(R, 1), 'Ohm')
print('used', round(Rs, 1), 'Ohm, fc =', round(fc, 1), 'Hz')
f = [10**(1 + k/50) for k in range(201)]
k = [1/sqrt(1 + (x/fc)**2) for x in f]
plt.semilogx(f, k)
plt.axvline(fc, color='red')
plt.grid(True)
plt.title('RC filter, 1.6k + 100n')
plt.get_current_fig_manager().window.move(2000, 80)
plt.show()
