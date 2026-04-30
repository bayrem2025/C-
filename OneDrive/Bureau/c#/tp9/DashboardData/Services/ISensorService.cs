using DashboardData.Models;

namespace DashboardData.Services;

public interface ISensorService
{
    Task<List<SensorData>> GetSensorsAsync();
    Task<List<Location>> GetLocationsAsync();
    Task<SensorData?> GetSensorByIdAsync(int id);
    Task AddSensorAsync(SensorData sensor);
    Task UpdateSensorAsync(SensorData sensor);
    Task DeleteSensorAsync(int id);
    Task<List<LocationStat>> GetAverageValueByLocationAsync();
}
