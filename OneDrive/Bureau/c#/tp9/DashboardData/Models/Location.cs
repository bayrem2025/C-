namespace DashboardData.Models;

public class Location
{
    public int Id { get; set; }
    public string Name { get; set; } = string.Empty;
    public ICollection<SensorData> Sensors { get; set; } = new List<SensorData>();
}
