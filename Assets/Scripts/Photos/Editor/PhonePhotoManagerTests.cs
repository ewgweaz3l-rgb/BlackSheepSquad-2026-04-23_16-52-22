using System.Linq;
using NUnit.Framework;
using BlackSheepSquad.Photos;

namespace BlackSheepSquad.Photos.Tests
{
    public class PhonePhotoManagerTests
    {
        private PhonePhoto AddAndDelete(string name = "test.jpg")
        {
            var p = new PhonePhoto(name);
            return p;
        }

        [Test]
        public void NewPhoto_IsNotDeleted()
        {
            var p = new PhonePhoto("photo.jpg");
            Assert.IsFalse(p.deletedAt.HasValue);
            Assert.IsFalse(p.IsDeleted);
        }

        [Test]
        public void DeletedPhoto_IsDeletedAndRecoverable()
        {
            var p = new PhonePhoto("photo.jpg");
            p.deletedAt = System.DateTime.UtcNow;

            Assert.IsTrue(p.IsDeleted);
            Assert.IsTrue(p.IsRecoverable(System.DateTime.UtcNow));
        }

        [Test]
        public void ExpiredPhoto_IsNotRecoverable()
        {
            var p = new PhonePhoto("photo.jpg");
            p.deletedAt = System.DateTime.UtcNow.AddDays(-31);

            Assert.IsTrue(p.IsDeleted);
            Assert.IsFalse(p.IsRecoverable(System.DateTime.UtcNow));
        }

        [Test]
        public void PermanentlyDeletedPhoto_IsNotDeleted()
        {
            var p = new PhonePhoto("photo.jpg");
            p.deletedAt = System.DateTime.UtcNow;
            p.isPermanentlyDeleted = true;

            Assert.IsFalse(p.IsDeleted);
        }
    }
}
