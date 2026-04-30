using DashboardData.Data;
using DashboardData.Models;
using Microsoft.EntityFrameworkCore;

namespace DashboardData.Services;

public class SensorService : ISensorService
{
    private readonly AppDbContext _context;

    public SensorService(AppDbContext context)
    {
        _context = context;
    }

    public async Task<List<SensorData>> GetSensorsAsync()
    {
        return await _context.Sensors.Include(s => s.Location).ToListAsync();
    }

    public async Task<List<Location>> GetLocationsAsync()
    {
        return await _context.Locations.ToListAsync();
    }

    public async Task<SensorData?> GetSensorByIdAsync(int id)
    {
        return await _context.Sensors.FindAsync(id);
    }

    public async Task AddSensorAsync(SensorData sensor)
    {
        sensor.LastUpdate = DateTime.Now;
        _context.Sensors.Add(sensor);
        await _context.SaveChangesAsync();
    }

    public async Task UpdateSensorAsync(SensorData sensor)
    {
        sensor.LastUpdate = DateTime.Now;
        _context.Sensors.Update(sensor);
        await _context.SaveChangesAsync();
    }

    public async Task DeleteSensorAsync(int id)
    {
        var sensor = await _context.Sensors.FindAsync(id);
        if (sensor != null)
        {
            _context.Sensors.Remove(sensor);
            await _context.SaveChangesAsync();
        }
    }

    public async Task<List<LocationStat>> GetAverageValueByLocationAsync()
    {
        // EF Core traduit ceci en : SELECT Location, AVG(Value) FROM Sensors GROUP BY Location
        return await _context.Sensors
            .Include(s => s.Location)
            .GroupBy(s => s.Location!.Name)
            .Select(g => new LocationStat
            {
                LocationName = g.Key ?? "Inconnu",
                AverageValue = g.Average(s => s.Value)
            })
            .ToListAsync();
    }
}
