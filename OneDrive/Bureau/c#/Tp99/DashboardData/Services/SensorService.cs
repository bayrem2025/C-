using DashboardData.Models;

namespace DashboardData.Services
{
    public class SensorService : ISensorService
    {
        private readonly List<SensorData> _sensors = new List<SensorData>()
        {
            new SensorData { Name = "Temp_Salon", Value = 22.5 },
            new SensorData { Name = "Hum_Cuisine", Value = 45.0 },
            new SensorData { Name = "C02_Bureau", Value = 800 },
            new SensorData { Name = "Temp_Chambre", Value = 20.0 },
            new SensorData { Name = "Hum_Salon", Value = 40.0 },
            new SensorData { Name = "Temp_Bureau", Value = 600 },
        };

        public async Task<List<SensorData>> GetSensorDataAsync()
        {
            await Task.Delay(2000);
            return _sensors;
        }

        public void AddSensor(SensorData sensorData)
        {
            _sensors.Add(sensorData);
        }

        public async Task<List<LocationStat>> GetAverageValueByLocationAsync()
        {
            await Task.CompletedTask;
            return _sensors
                .GroupBy(s => s.Name.Split('_')[1])
                .Select(g => new LocationStat
                {
                    LocationName = g.Key ?? "Inconnu",
                    AverageValue = g.Average(s => s.Value)
                })
                .ToList();
        }
    }
}
