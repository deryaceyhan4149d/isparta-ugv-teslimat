%% ENM-333 Isparta UGV Projesi - R7 ve R9 Kontrol Simulasyonlari
clear; clc; close all;

dt = 0.01;

%% 1) R7: Yaya Algilama ve Guvenli Durus Modeli
t_r7 = 0:dt:20;
% 8-13 saniye arasi yaya algilandi (1), diger zamanlarda yol acik (0)
yaya_sinyal = double((t_r7 >= 8) & (t_r7 < 13));
v_ref = 1.5 * (1 - yaya_sinyal);   % Normal hiz 1.5 m/s, yaya varsa 0 m/s

tau = 0.8;                         % Frenleme/motor zaman sabiti
v = zeros(size(t_r7));
v(1) = 1.5;

for i = 2:length(t_r7)
    dv = (v_ref(i-1) - v(i-1)) / tau;
    v(i) = v(i-1) + dv * dt;
end

figure('Name', 'R7 Yaya Algilama ve Durus', 'Color', 'w');
plot(t_r7, v, 'b-', 'LineWidth', 2.2); hold on;
stairs(t_r7, yaya_sinyal, 'r--', 'LineWidth', 1.6);
grid on;
xlabel('Zaman (saniye)');
ylabel('Hiz (m/s) / Sinyal (0-1)');
title('R7 Modeli: Yaya Algilama ve Guvenli Durus Tepkisi');
legend('UGV Hizi (m/s)', 'Yaya Sinyali (0/1)', 'Location', 'southwest');
ylim([-0.1 1.8]);
saveas(gcf, 'matlab_r7_yaya.png');

%% 2) R9: Ilac Bolmesi PI Sicaklik Kontrolu (2-8 C)
t_r9 = 0:dt:60;
T_ref = 5.0;                       % Hedef sicaklik (5 C)
Kp = 0.5;                          % Oransal kazanc
Ki = 0.02;                         % Integral kazanc
dis_etki = 0.2;                    % Dis ortam isinma etkisi

T = zeros(size(t_r9));
T(1) = 8.0;                        % Baslangic sicakligi (8 C)
integral_hata = 0;

for i = 2:length(t_r9)
    hata = T_ref - T(i-1);
    integral_hata = integral_hata + hata * dt;
    u = Kp * hata + Ki * integral_hata;   % PI kontrol cikisi
    dT = u + dis_etki;
    T(i) = T(i-1) + dT * dt;
end

figure('Name', 'R9 Ilac Bolmesi Sicaklik Kontrolu', 'Color', 'w');
plot(t_r9, T, 'g-', 'LineWidth', 2.2); hold on;
yline(5.0, 'b--', 'LineWidth', 1.4);
yline(2.0, 'k:', 'LineWidth', 1.2);
yline(8.0, 'k:', 'LineWidth', 1.2);
grid on;
xlabel('Zaman (saniye)');
ylabel('Sicaklik (C)');
title('R9 Modeli: Ilac Bolmesi Kapali Cevrim PI Sicaklik Kontrolu');
legend('Bolme Sicakligi (C)', 'Hedef (5 C)', 'Guvenli Sinirlar (2-8 C)', 'Location', 'northeast');
ylim([1.5 9.0]);
saveas(gcf, 'matlab_r9_sicaklik.png');

fprintf('R7 Minimum Hiz: %.3f m/s\n', min(v));
fprintf('R9 Son Sicaklik (t=60 s): %.3f C\n', T(end));