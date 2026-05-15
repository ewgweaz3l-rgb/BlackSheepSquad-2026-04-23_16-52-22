using System;
using UnityEngine;

namespace BlackSheepSquad.Photos
{
    [Serializable]
    public class PhonePhoto
    {
        public string id;
        public string displayName;
        public Texture2D thumbnail;
        public DateTime takenAt;
        public DateTime? deletedAt;
        public bool isPermanentlyDeleted;

        public bool IsDeleted => deletedAt.HasValue && !isPermanentlyDeleted;

        // Photos stay recoverable for 30 in-game days after deletion.
        public bool IsRecoverable(DateTime now) =>
            IsDeleted && (now - deletedAt.Value).TotalDays < 30;

        public PhonePhoto(string name, Texture2D tex = null)
        {
            id = Guid.NewGuid().ToString();
            displayName = name;
            thumbnail = tex;
            takenAt = DateTime.UtcNow;
        }
    }
}
