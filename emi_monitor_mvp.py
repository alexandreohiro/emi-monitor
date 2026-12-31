#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MVP - Monitor de Interferência Eletromagnética (EMI) via Análise de RSSI
Captura volatilidade do sinal Wi-Fi como indicador indireto de instabilidade elétrica.

Dependências: bibliotecas padrão Python (os, re, subprocess, math, time, sys, platform)
Uso: python3 emi_monitor_mvp.py [--threshold VALOR]
Exemplo: python3 emi_monitor_mvp.py --threshold 5.0
"""

import os
import re
import subprocess
import math
import time
import sys
import platform
from collections import deque
from datetime import datetime


class EMIMonitor:
    """
    Monitora volatilidade do RSSI Wi-Fi para detectar interferência eletromagnética.
    """

    def __init__(self, window_size=10, threshold_std=5.0):
        """
        Inicializa o monitor com parâmetros de janela móvel e limiar de alerta.

        Args:
            window_size (int): Tamanho da janela deslizante (padrão: 10 leituras)
            threshold_std (float): Desvio padrão máximo para "ESTÁVEL" (padrão: 5.0 dBm)
        """
        self.window_size = window_size
        self.threshold_std = threshold_std
        self.rssi_window = deque(maxlen=window_size)
        self.so = platform.system()
        self.initialized = False

    def capture_rssi_windows(self):
        """
        Captura RSSI no Windows usando 'netsh wlan show interfaces'.
        Extrai valor "Sinal" em porcentagem e converte para dBm aproximado.

        Retorna:
            int: Valor RSSI em dBm, ou None se falhar
        """
        try:
            output = subprocess.check_output(
                ["netsh", "wlan", "show", "interfaces"],
                stderr=subprocess.DEVNULL,
                text=True
            )
            # Procura por "Signal" ou "Sinal" (português) seguido de porcentagem
            match = re.search(r"(?:Signal|Sinal)\s*:\s*(\d+)\s*%", output, re.IGNORECASE)
            if match:
                signal_percent = int(match.group(1))
                # Conversão aproximada: dBm ≈ (porcentagem / 2) - 100
                rssi_dbm = (signal_percent / 2) - 100
                return round(rssi_dbm, 1)
            else:
                return None
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            print(f"[ERRO] Falha ao executar netsh: {e}", file=sys.stderr)
            return None
        except Exception as e:
            print(f"[ERRO] Exceção inesperada em capture_rssi_windows: {e}", file=sys.stderr)
            return None

    def capture_rssi_linux(self):
        """
        Captura RSSI no Linux usando 'iwconfig' ou extração de /proc/net/wireless.
        Extrai valor em dBm do output de iwconfig.

        Retorna:
            float: Valor RSSI em dBm, ou None se falhar
        """
        try:
            # Tenta primeiro iwconfig
            output = subprocess.check_output(
                ["iwconfig"],
                stderr=subprocess.DEVNULL,
                text=True
            )
            # Procura por "Signal level" em padrão como "-50 dBm" ou "50/70"
            match = re.search(r"Signal level[=:]\s*(-?\d+)\s*dBm", output, re.IGNORECASE)
            if match:
                return float(match.group(1))
            # Fallback: procura por padrão "X/70" (valor relativo)
            match = re.search(r"Signal level[=:]\s*(\d+)/70", output, re.IGNORECASE)
            if match:
                relative = int(match.group(1))
                # Conversão aproximada de relativo para dBm
                rssi_dbm = (relative / 70.0) * 50 - 100
                return round(rssi_dbm, 1)
            else:
                return None
        except (subprocess.CalledProcessError, FileNotFoundError):
            # Fallback para /proc/net/wireless se iwconfig não existir
            try:
                with open("/proc/net/wireless", "r") as f:
                    lines = f.readlines()
                    if len(lines) > 2:
                        # Última interface listada; extrai campos
                        parts = lines[-1].split()
                        if len(parts) >= 4:
                            # Campo 3 é o signal level em dBm, escrito como "-56."
                            signal_level = float(parts[3])
                            return signal_level
                return None
            except (FileNotFoundError, ValueError, IndexError):
                return None
        except Exception as e:
            print(f"[ERRO] Exceção inesperada em capture_rssi_linux: {e}", file=sys.stderr)
            return None

    def get_rssi(self):
        """
        Detecta SO e captura RSSI nativo.

        Retorna:
            float: Valor RSSI em dBm, ou None se falhar
        """
        if self.so == "Windows":
            return self.capture_rssi_windows()
        elif self.so == "Linux":
            return self.capture_rssi_linux()
        else:
            print(f"[ERRO] Sistema Operacional '{self.so}' não suportado.", file=sys.stderr)
            return None

    def calculate_std_dev(self):
        """
        Calcula o desvio padrão dos valores armazenados na janela móvel.
        Fórmula: σ = sqrt(Σ(xi - média)² / n)

        Retorna:
            float: Desvio padrão, ou 0.0 se janela vazia ou com 1 elemento
        """
        if len(self.rssi_window) < 2:
            return 0.0

        media = sum(self.rssi_window) / len(self.rssi_window)
        variancia = sum((x - media) ** 2 for x in self.rssi_window) / len(self.rssi_window)
        std_dev = math.sqrt(variancia)
        return round(std_dev, 2)

    def classify_status(self, std_dev):
        """
        Classifica o status de estabilidade baseado no desvio padrão.

        Args:
            std_dev (float): Desvio padrão calculado

        Retorna:
            str: Status em três níveis: "ESTÁVEL", "MODERADO" ou "ALERTA"
        """
        if std_dev < self.threshold_std:
            return "ESTÁVEL"
        elif std_dev < (self.threshold_std * 1.5):
            return "MODERADO"
        else:
            return "ALERTA"

    def format_output(self, timestamp, rssi, std_dev, status):
        """
        Formata linha de log para saída no terminal.

        Args:
            timestamp (str): Horário da leitura
            rssi (float): Valor RSSI atual em dBm
            std_dev (float): Desvio padrão calculado
            status (str): Classificação de status

        Retorna:
            str: Linha formatada para exibição
        """
        return (
            f"[{timestamp}] | "
            f"RSSI: {rssi:>7.1f} dBm | "
            f"σ (Std): {std_dev:>6.2f} | "
            f"Status: {status}"
        )

    def run(self, interval=1.0):
        """
        Loop principal de monitoramento contínuo.

        Args:
            interval (float): Intervalo entre leituras em segundos (padrão: 1.0)
        """
        print(f"[INICIO] Monitor EMI iniciado no {self.so}")
        print(f"[CONFIG] Tamanho de janela: {self.window_size} | Limiar σ: {self.threshold_std}")
        print("-" * 80)
        print(f"{'Horário':<12} | {'RSSI (dBm)':<12} | {'Desvio Padrão':<14} | {'Status':<10}")
        print("-" * 80)

        try:
            while True:
                rssi = self.get_rssi()

                if rssi is None:
                    print(
                        f"[{datetime.now().strftime('%H:%M:%S')}] [AVISO] "
                        "Falha ao capturar RSSI. Verifique conexão Wi-Fi.",
                        file=sys.stderr
                    )
                    time.sleep(interval)
                    continue

                self.rssi_window.append(rssi)
                std_dev = self.calculate_std_dev()
                status = self.classify_status(std_dev)
                timestamp = datetime.now().strftime('%H:%M:%S')

                log_line = self.format_output(timestamp, rssi, std_dev, status)
                print(log_line)

                time.sleep(interval)

        except KeyboardInterrupt:
            print("\n" + "-" * 80)
            print("[PARADA] Monitor interrompido pelo usuário (Ctrl+C)")
            print(f"[RESUMO] Leituras coletadas: {len(self.rssi_window)}")
            if len(self.rssi_window) > 0:
                media_rssi = sum(self.rssi_window) / len(self.rssi_window)
                print(f"[RESUMO] RSSI médio: {media_rssi:.1f} dBm")
        except Exception as e:
            print(
                f"\n[ERRO] Exceção não tratada no loop principal: {e}",
                file=sys.stderr
            )
            sys.exit(1)


def parse_arguments():
    """
    Faz parsing simples de argumentos de linha de comando.

    Retorna:
        tuple: (threshold_std, interval) com valores padrão se não especificado
    """
    threshold_std = 5.0
    interval = 1.0

    for i, arg in enumerate(sys.argv[1:], start=1):
        if arg == "--threshold" and i < len(sys.argv) - 1:
            try:
                threshold_std = float(sys.argv[i + 1])
            except ValueError:
                print(f"[AVISO] Valor inválido para --threshold: {sys.argv[i + 1]}", file=sys.stderr)
        elif arg == "--interval" and i < len(sys.argv) - 1:
            try:
                interval = float(sys.argv[i + 1])
            except ValueError:
                print(f"[AVISO] Valor inválido para --interval: {sys.argv[i + 1]}", file=sys.stderr)
        elif arg in ["--help", "-h"]:
            print("Uso: python3 emi_monitor_mvp.py [--threshold VALOR] [--interval VALOR]")
            print("  --threshold VALOR : Desvio padrão máximo para 'ESTÁVEL' (padrão: 5.0)")
            print("  --interval VALOR  : Intervalo entre leituras em segundos (padrão: 1.0)")
            sys.exit(0)

    return threshold_std, interval


if __name__ == "__main__":
    threshold_std, interval = parse_arguments()

    monitor = EMIMonitor(window_size=10, threshold_std=threshold_std)
    monitor.run(interval=interval)
