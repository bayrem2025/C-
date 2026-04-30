using DashboardData.Models;

namespace DashboardData.Services
{
    public interface ISensorService
    {
        Task<List<SensorData>> GetSensorDataAsync();
        Task<List<LocationStat>> GetAverageValueByLocationAsync();
        void AddSensor(SensorData sensorData);
    }
}
