using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Events;

namespace BlackSheepSquad.Photos
{
    public class PhonePhotoManager : MonoBehaviour
    {
        public static PhonePhotoManager Instance { get; private set; }

        [Header("Settings")]
        [Tooltip("Max MB of storage before the phone forces a cleanup prompt.")]
        [SerializeField] private float storageLimitMB = 512f;

        [Header("Events")]
        public UnityEvent<PhonePhoto> onPhotoDeleted;
        public UnityEvent<PhonePhoto> onPhotoRecovered;
        public UnityEvent<PhonePhoto> onPhotoPermanentlyDeleted;

        private readonly List<PhonePhoto> _photos = new();

        public IReadOnlyList<PhonePhoto> AllPhotos => _photos;
        public IEnumerable<PhonePhoto> ActivePhotos => _photos.Where(p => !p.deletedAt.HasValue);
        public IEnumerable<PhonePhoto> DeletedPhotos => _photos.Where(p => p.IsDeleted);

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }
            Instance = this;
            DontDestroyOnLoad(gameObject);
        }

        public PhonePhoto AddPhoto(string name, Texture2D thumbnail = null)
        {
            var photo = new PhonePhoto(name, thumbnail);
            _photos.Add(photo);
            return photo;
        }

        public bool DeletePhoto(string photoId)
        {
            var photo = Find(photoId);
            if (photo == null || photo.deletedAt.HasValue) return false;

            photo.deletedAt = DateTime.UtcNow;
            onPhotoDeleted?.Invoke(photo);
            return true;
        }

        public bool RecoverPhoto(string photoId)
        {
            var photo = Find(photoId);
            if (photo == null || !photo.IsRecoverable(DateTime.UtcNow)) return false;

            photo.deletedAt = null;
            onPhotoRecovered?.Invoke(photo);
            return true;
        }

        // Recover every deletable photo — restores the whole "cleared storage" batch.
        public int RecoverAll()
        {
            var recoverable = _photos
                .Where(p => p.IsRecoverable(DateTime.UtcNow))
                .ToList();

            foreach (var photo in recoverable)
            {
                photo.deletedAt = null;
                onPhotoRecovered?.Invoke(photo);
            }
            return recoverable.Count;
        }

        public bool PermanentlyDelete(string photoId)
        {
            var photo = Find(photoId);
            if (photo == null) return false;

            photo.isPermanentlyDeleted = true;
            onPhotoPermanentlyDeleted?.Invoke(photo);
            return true;
        }

        // Simulates clearing storage: deletes all active photos at once.
        public int ClearStorage()
        {
            var active = ActivePhotos.ToList();
            foreach (var photo in active) DeletePhoto(photo.id);
            return active.Count;
        }

        private PhonePhoto Find(string id) =>
            _photos.FirstOrDefault(p => p.id == id && !p.isPermanentlyDeleted);
    }
}
