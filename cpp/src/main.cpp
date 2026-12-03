// Módulo C++ de priorización de alertas para AlertaRetiro Perú.
// Demuestra POO, una lista abstracta ordenada y recorridos recursivos.

#include <algorithm>
#include <cstddef>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

class GrupoAlerta {
private:
    std::string codigo_;
    std::string nivel_;
    std::string gestion_;
    double riesgo_;
    double tasa_esperada_;

public:
    GrupoAlerta(std::string codigo, std::string nivel, std::string gestion,
                double riesgo, double tasaEsperada)
        : codigo_(std::move(codigo)), nivel_(std::move(nivel)),
          gestion_(std::move(gestion)), riesgo_(riesgo),
          tasa_esperada_(tasaEsperada) {}

    const std::string& codigo() const { return codigo_; }
    const std::string& nivel() const { return nivel_; }
    const std::string& gestion() const { return gestion_; }
    double riesgo() const { return riesgo_; }
    double tasaEsperada() const { return tasa_esperada_; }
};

// Tipo de dato abstracto: el usuario inserta y consulta grupos, sin manipular
// directamente el vector que almacena internamente la lista de prioridades.
class ListaPrioridad {
private:
    std::vector<GrupoAlerta> grupos_;

    std::size_t contarDesdeRecursivo(std::size_t indice,
                                     double umbral) const {
        if (indice >= grupos_.size() || grupos_[indice].riesgo() < umbral) {
            return 0;
        }
        return 1 + contarDesdeRecursivo(indice + 1, umbral);
    }

    void mostrarDesdeRecursivo(std::size_t indice,
                               std::size_t limite) const {
        if (indice >= grupos_.size() || indice >= limite) {
            return;
        }
        const auto& grupo = grupos_[indice];
        std::cout << std::left << std::setw(12) << grupo.codigo()
                  << std::setw(30) << grupo.nivel()
                  << std::setw(12) << grupo.gestion()
                  << std::right << std::setw(9) << std::fixed
                  << std::setprecision(2) << grupo.riesgo() << "%"
                  << std::setw(13) << grupo.tasaEsperada() << "%\n";
        mostrarDesdeRecursivo(indice + 1, limite);
    }

public:
    void insertarOrdenado(const GrupoAlerta& grupo) {
        const auto posicion = std::lower_bound(
            grupos_.begin(), grupos_.end(), grupo,
            [](const GrupoAlerta& actual, const GrupoAlerta& nuevo) {
                return actual.riesgo() > nuevo.riesgo();
            });
        grupos_.insert(posicion, grupo);
    }

    std::size_t cantidad() const { return grupos_.size(); }

    std::size_t contarSobreUmbralRecursivo(double umbral) const {
        return contarDesdeRecursivo(0, umbral);
    }

    void mostrarTopRecursivo(std::size_t limite) const {
        std::cout << std::left << std::setw(12) << "Código"
                  << std::setw(30) << "Nivel"
                  << std::setw(12) << "Gestión"
                  << std::right << std::setw(10) << "Riesgo"
                  << std::setw(16) << "Tasa esperada\n";
        std::cout << std::string(80, '-') << '\n';
        mostrarDesdeRecursivo(0, limite);
    }
};

std::vector<std::string> separarCSV(const std::string& linea) {
    std::vector<std::string> campos;
    std::stringstream flujo(linea);
    std::string campo;
    while (std::getline(flujo, campo, ',')) {
        campos.push_back(campo);
    }
    return campos;
}

int main(int argc, char* argv[]) {
    const std::string ruta = argc > 1
        ? argv[1]
        : "examples/predicciones_demo.csv";
    const double umbral = argc > 2 ? std::stod(argv[2]) : 50.0;

    std::ifstream archivo(ruta);
    if (!archivo) {
        std::cerr << "No se pudo abrir " << ruta
                  << ". Genera primero las predicciones desde Python.\n";
        return 1;
    }

    std::string linea;
    std::getline(archivo, linea); // Encabezado del CSV.
    ListaPrioridad alertas;
    std::size_t filasInvalidas = 0;

    while (std::getline(archivo, linea)) {
        if (linea.empty()) continue;
        const auto campos = separarCSV(linea);
        if (campos.size() < 5) {
            ++filasInvalidas;
            continue;
        }
        try {
            alertas.insertarOrdenado(GrupoAlerta(
                campos[0], campos[1], campos[2],
                std::stod(campos[3]), std::stod(campos[4])));
        } catch (const std::exception&) {
            ++filasInvalidas;
        }
    }

    if (alertas.cantidad() == 0) {
        std::cerr << "El CSV no contiene predicciones válidas.\n";
        return 1;
    }

    std::cout << "AlertaRetiro Perú - Prioridad de grupos\n"
              << "Predicciones cargadas: " << alertas.cantidad() << '\n'
              << "Grupos con puntaje >= " << umbral << "%: "
              << alertas.contarSobreUmbralRecursivo(umbral) << '\n';
    if (filasInvalidas > 0) {
        std::cout << "Filas omitidas por formato inválido: "
                  << filasInvalidas << '\n';
    }
    std::cout << "\nDiez grupos con mayor puntaje de riesgo\n";
    alertas.mostrarTopRecursivo(10);
    return 0;
}
