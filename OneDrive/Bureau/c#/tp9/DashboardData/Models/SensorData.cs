namespace DashboardData.Models;

public class SensorData
{
    public int Id { get; set; }
    public string Name { get; set; } = string.Empty;
    public double Value { get; set; }
    public DateTime LastUpdate { get; set; }
    public int? LocationId { get; set; }
    public Location? Location { get; set; }
}

public class LocationStat
{
    public string LocationName { get; set; } = string.Empty;
    public double AverageValue { get; set; }
}
